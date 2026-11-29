"""
app/ml_models.py  –  Load ML models at startup; provide prediction helpers
"""
from __future__ import annotations
import logging
import math
from pathlib import Path
from typing import Optional

import numpy as np

log = logging.getLogger("forestguard.ml")

MODEL_DIR = Path(__file__).resolve().parent.parent / "models"

# Loaded at startup
_xgb_model = None
_rf_model  = None


def load_models() -> None:
    global _xgb_model, _rf_model

    xgb_path = MODEL_DIR / "xgb_fire_risk.joblib"
    rf_path  = MODEL_DIR / "rf_forest_loss.joblib"

    try:
        import joblib
        if xgb_path.exists():
            _xgb_model = joblib.load(xgb_path)
            log.info(f"Loaded XGBoost model from {xgb_path}")
        else:
            log.warning("XGBoost model not found – will use heuristic formula")

        if rf_path.exists():
            _rf_model = joblib.load(rf_path)
            log.info(f"Loaded RandomForest model from {rf_path}")
        else:
            log.warning("RandomForest model not found – will use heuristic formula")

    except Exception as exc:
        log.error(f"Model loading failed: {exc}")


def _heuristic_fire_risk(
    temp: float, humidity: float, wind: float, rain: float, slope: float
) -> float:
    """
    Simple weighted heuristic when no trained model is available.
    Returns probability in [0, 1].
    """
    score = (
        max(0, (temp - 15) / 30) * 0.30
        + max(0, (1 - humidity / 95)) * 0.25
        + min(1, wind / 80) * 0.20
        + max(0, (1 - rain / 300)) * 0.15
        + min(1, slope / 45) * 0.10
    )
    return float(np.clip(score, 0.0, 1.0))


def predict_fire_risk(
    ndvi: float, nbr: float,
    temp: float, humidity: float, wind: float, rain: float, slope: float,
) -> tuple[float, str]:
    """
    Returns (probability, model_used).
    """
    if _xgb_model is not None:
        try:
            features = np.array([[ndvi, nbr, temp, humidity, wind, rain, slope]])
            prob = float(np.clip(_xgb_model.predict(features)[0], 0.0, 1.0))
            return prob, "xgboost"
        except Exception as exc:
            log.warning(f"XGBoost predict failed: {exc} – using heuristic")

    prob = _heuristic_fire_risk(temp, humidity, wind, rain, slope)
    return prob, "heuristic"


def risk_level(prob: float) -> str:
    if prob < 0.35:
        return "Low"
    if prob < 0.65:
        return "Medium"
    return "High"


def forest_status(ndvi: float) -> str:
    if ndvi >= 0.55:
        return "Healthy"
    if ndvi >= 0.35:
        return "Moderate"
    return "Stressed"


RECOMMENDATIONS = {
    "Low": [
        "Continue routine forest patrols.",
        "Maintain existing firebreak lines.",
        "Monitor weather forecasts seasonally.",
    ],
    "Medium": [
        "Increase patrol frequency in high-density areas.",
        "Clear dry undergrowth along access roads.",
        "Alert local fire departments and forest officers.",
        "Restrict open burning within 5 km radius.",
    ],
    "High": [
        "🚨 Issue immediate fire-risk alert to authorities.",
        "Deploy pre-positioned firefighting crews.",
        "Activate aerial surveillance drones.",
        "Enforce complete prohibition of open fires.",
        "Prepare evacuation routes for nearby communities.",
        "Coordinate with NDRF / State Disaster Management.",
    ],
}
