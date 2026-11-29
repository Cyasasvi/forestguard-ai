"""
ml/train.py  –  ForestGuard AI  –  Model Training Pipeline
===========================================================
Models trained:
  1. Random Forest  – forest-loss binary classification
  2. XGBoost        – fire-risk regression (probability 0-1)
  3. Prophet        – NDVI time-series forecasting (per-pixel trend)

Features used: ndvi, nbr, temp, humidity, wind, rain, slope
Outputs saved to: backend/models/
"""

from __future__ import annotations

import os
import sys
import json
import warnings
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import (
    accuracy_score, f1_score, classification_report,
    mean_absolute_error, r2_score,
)
from sklearn.preprocessing import StandardScaler
import xgboost as xgb

warnings.filterwarnings("ignore")
logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s")
log = logging.getLogger("forestguard.train")

# ── Paths ─────────────────────────────────────────────────────────────────────
ROOT         = Path(__file__).resolve().parent.parent
DATA_DIR     = ROOT / "ml" / "data"
MODEL_DIR    = ROOT / "backend" / "models"
DATA_CSV     = DATA_DIR / "samples.csv"
FIGURES_DIR  = ROOT / "ml" / "figures"

for d in [DATA_DIR, MODEL_DIR, FIGURES_DIR]:
    d.mkdir(parents=True, exist_ok=True)

FEATURES     = ["ndvi", "nbr", "temp", "humidity", "wind", "rain", "slope"]
RANDOM_STATE = 42
N_SAMPLES    = 8_000


# ── 1. Synthetic data generator ───────────────────────────────────────────────
def generate_synthetic_data(n: int = N_SAMPLES, seed: int = RANDOM_STATE) -> pd.DataFrame:
    """
    Generate plausible synthetic forest-monitoring samples.
    Spatial groups simulate geographic tiles for spatial CV.
    """
    rng = np.random.default_rng(seed)

    # Spatial tile IDs (simulate 40 geographic tiles)
    tile_id = rng.integers(0, 40, size=n)

    ndvi       = rng.uniform(0.1, 0.9, n)
    nbr        = ndvi * 0.9 + rng.uniform(-0.1, 0.1, n)
    temp       = rng.uniform(15, 45, n)          # °C
    humidity   = rng.uniform(10, 95, n)          # %
    wind       = rng.uniform(0, 80, n)           # km/h
    rain       = rng.uniform(0, 300, n)          # mm/month
    slope      = rng.uniform(0, 45, n)           # degrees

    # Forest-loss label: low NDVI + low NBR → more likely deforested
    deforested_score = (1 - ndvi) * 0.5 + (1 - np.clip(nbr, 0, 1)) * 0.3 + rng.uniform(0, 0.2, n)
    forest_loss      = (deforested_score > 0.55).astype(int)

    # Fire-risk (0-1): high temp, low humidity, high wind, low rain → higher risk
    fire_score = (
        (temp - 15) / 30 * 0.30
        + (1 - humidity / 95) * 0.25
        + wind / 80 * 0.20
        + (1 - np.clip(rain, 0, 300) / 300) * 0.15
        + slope / 45 * 0.10
    )
    fire_risk = np.clip(fire_score + rng.normal(0, 0.05, n), 0, 1)

    df = pd.DataFrame({
        "tile_id"   : tile_id,
        "ndvi"      : ndvi,
        "nbr"       : np.clip(nbr, -1, 1),
        "temp"      : temp,
        "humidity"  : humidity,
        "wind"      : wind,
        "rain"      : rain,
        "slope"     : slope,
        "forest_loss": forest_loss,
        "fire_risk" : fire_risk,
    })
    return df


def load_or_generate_data() -> pd.DataFrame:
    if DATA_CSV.exists():
        log.info(f"Loading data from {DATA_CSV}")
        return pd.read_csv(DATA_CSV)
    log.info("No samples.csv found – generating synthetic dataset …")
    df = generate_synthetic_data()
    df.to_csv(DATA_CSV, index=False)
    log.info(f"Synthetic dataset saved → {DATA_CSV}  ({len(df)} rows)")
    return df


# ── 2. Spatial train/test split ────────────────────────────────────────────────
def spatial_split(df: pd.DataFrame, test_size: float = 0.2):
    """
    Hold out entire spatial tiles for the test set so the model is
    evaluated on unseen geographic regions (no spatial autocorrelation leak).
    """
    gss = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=RANDOM_STATE)
    train_idx, test_idx = next(gss.split(df, groups=df["tile_id"]))
    return df.iloc[train_idx], df.iloc[test_idx]


# ── 3. Random Forest – Forest-loss classifier ─────────────────────────────────
def train_forest_loss(train: pd.DataFrame, test: pd.DataFrame):
    log.info("Training Random Forest (forest-loss classification) …")
    X_tr, y_tr = train[FEATURES].values, train["forest_loss"].values
    X_te, y_te = test[FEATURES].values,  test["forest_loss"].values

    model = RandomForestClassifier(
        n_estimators=300, max_depth=12, min_samples_leaf=4,
        class_weight="balanced", n_jobs=-1, random_state=RANDOM_STATE,
    )
    model.fit(X_tr, y_tr)
    y_pred = model.predict(X_te)

    acc = accuracy_score(y_te, y_pred)
    f1  = f1_score(y_te, y_pred, average="weighted")
    log.info(f"  RandomForest  Accuracy={acc:.4f}  F1={f1:.4f}")
    print(classification_report(y_te, y_pred, target_names=["Intact", "Deforested"]))

    # Feature importance plot
    fi = pd.Series(model.feature_importances_, index=FEATURES).sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(7, 4))
    sns.barplot(x=fi.values, y=fi.index, palette="Greens_r", ax=ax)
    ax.set_title("Random Forest – Feature Importances")
    ax.set_xlabel("Importance")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "rf_feature_importance.png", dpi=120)
    plt.close(fig)

    out_path = MODEL_DIR / "rf_forest_loss.joblib"
    joblib.dump(model, out_path)
    log.info(f"  Saved → {out_path}")
    return model, {"accuracy": acc, "f1": f1}


# ── 4. XGBoost – Fire-risk regressor ──────────────────────────────────────────
def train_fire_risk(train: pd.DataFrame, test: pd.DataFrame):
    log.info("Training XGBoost (fire-risk regression) …")
    X_tr, y_tr = train[FEATURES].values, train["fire_risk"].values
    X_te, y_te = test[FEATURES].values,  test["fire_risk"].values

    model = xgb.XGBRegressor(
        n_estimators=400, max_depth=6, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8,
        objective="reg:squarederror", eval_metric="mae",
        n_jobs=-1, random_state=RANDOM_STATE, verbosity=0,
    )
    model.fit(X_tr, y_tr, eval_set=[(X_te, y_te)], verbose=False)

    y_pred = model.predict(X_te)
    mae    = mean_absolute_error(y_te, y_pred)
    r2     = r2_score(y_te, y_pred)
    log.info(f"  XGBoost  MAE={mae:.4f}  R²={r2:.4f}")

    # Scatter plot
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.scatter(y_te, y_pred, alpha=0.3, s=10, color="#c0392b")
    ax.plot([0, 1], [0, 1], "k--", lw=1)
    ax.set_xlabel("True fire risk")
    ax.set_ylabel("Predicted fire risk")
    ax.set_title("XGBoost – Fire Risk (Test Set)")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "xgb_fire_risk_scatter.png", dpi=120)
    plt.close(fig)

    out_path = MODEL_DIR / "xgb_fire_risk.joblib"
    joblib.dump(model, out_path)
    log.info(f"  Saved → {out_path}")
    return model, {"mae": mae, "r2": r2}


# ── 5. Prophet – NDVI time-series forecasting ─────────────────────────────────
def train_ndvi_prophet(df: pd.DataFrame):
    """
    Fits a Prophet model on the aggregate mean-NDVI per year (synthetic).
    In production you would fit one model per pixel / region.
    """
    log.info("Training Prophet (NDVI trend forecasting) …")
    try:
        from prophet import Prophet  # type: ignore
    except ImportError:
        log.warning("prophet not installed – skipping NDVI forecasting model.")
        return None, {}

    # Build a simple annual NDVI series 2018-2026 (synthetic)
    base_ndvi = 0.65
    years      = list(range(2018, 2027))
    ndvi_vals  = [base_ndvi - 0.012 * (y - 2018) + np.random.normal(0, 0.01) for y in years]

    prophet_df = pd.DataFrame({
        "ds": pd.to_datetime([f"{y}-07-01" for y in years]),
        "y" : ndvi_vals,
    })

    model = Prophet(
        yearly_seasonality=False,
        weekly_seasonality=False,
        daily_seasonality=False,
        changepoint_prior_scale=0.05,
    )
    model.fit(prophet_df)

    future   = model.make_future_dataframe(periods=4, freq="YS")
    forecast = model.predict(future)

    # Plot
    fig = model.plot(forecast)
    fig.suptitle("Prophet – NDVI Trend & Forecast", fontsize=12)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "prophet_ndvi_forecast.png", dpi=120)
    plt.close(fig)

    out_path = MODEL_DIR / "prophet_ndvi.joblib"
    joblib.dump(model, out_path)
    log.info(f"  Saved → {out_path}")
    return model, {"status": "fitted", "periods_forecast": 4}


# ── 6. Save metadata ───────────────────────────────────────────────────────────
def save_metadata(metrics: dict):
    path = MODEL_DIR / "metrics.json"
    with open(path, "w") as f:
        json.dump(metrics, f, indent=2)
    log.info(f"Metrics saved → {path}")


# ── Main ───────────────────────────────────────────────────────────────────────
def main():
    log.info("=" * 60)
    log.info("ForestGuard AI – Model Training Pipeline")
    log.info("=" * 60)

    df           = load_or_generate_data()
    train, test  = spatial_split(df)
    log.info(f"Spatial split: train={len(train)}  test={len(test)}")

    rf_model,  rf_metrics  = train_forest_loss(train, test)
    xgb_model, xgb_metrics = train_fire_risk(train, test)
    prp_model, prp_metrics = train_ndvi_prophet(df)

    all_metrics = {
        "random_forest": rf_metrics,
        "xgboost":       xgb_metrics,
        "prophet":       prp_metrics,
    }
    save_metadata(all_metrics)

    log.info("\n" + "=" * 60)
    log.info("Training complete. Models saved to backend/models/")
    log.info(f"  RF  – Accuracy {rf_metrics['accuracy']:.4f}  F1 {rf_metrics['f1']:.4f}")
    log.info(f"  XGB – MAE {xgb_metrics['mae']:.4f}  R² {xgb_metrics['r2']:.4f}")
    log.info("=" * 60)

    return all_metrics


if __name__ == "__main__":
    main()
