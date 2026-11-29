"""
app/routes.py  –  All FastAPI route handlers
"""
from __future__ import annotations
import logging
import uuid
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from .auth import (
    hash_password, verify_password, create_access_token, get_current_user,
)
from .config import settings
from .database import get_db
from .gee_client import get_ndvi_series, get_canopy_height
from .ml_models import (
    predict_fire_risk, risk_level, forest_status, RECOMMENDATIONS,
)
from .carbon import tree_metrics, forecast as carbon_forecast
from .models import (
    RegisterRequest, LoginRequest, TokenResponse,
    ForestHealthRequest, ForestHealthResponse, NDVIPoint,
    CanopyHeightRequest, CanopyHeightResponse,
    FireRiskRequest, FireRiskResponse,
    TreeAnalysisRequest, TreeAnalysisResponse,
    OxygenForecastRequest, OxygenForecastResponse, ForecastYearPoint,
)

log    = logging.getLogger("forestguard.routes")
router = APIRouter()

YEARS  = list(range(2018, 2027))


# ── Health ────────────────────────────────────────────────────────────────────
@router.get("/health")
async def health():
    return {"status": "ok", "service": "ForestGuard AI", "version": "1.0.0"}


# ── Auth ──────────────────────────────────────────────────────────────────────
@router.post("/register", response_model=TokenResponse)
async def register(body: RegisterRequest):
    db = get_db()
    existing = await db["users"].find_one({"email": body.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user_id  = str(uuid.uuid4())
    user_doc = {
        "_id":        user_id,
        "name":       body.name,
        "email":      body.email,
        "password":   hash_password(body.password),
        "created_at": datetime.utcnow().isoformat(),
    }
    await db["users"].insert_one(user_doc)

    token = create_access_token({"sub": user_id, "email": body.email})
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest):
    db   = get_db()
    user = await db["users"].find_one({"email": body.email})
    if not user or not verify_password(body.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token({"sub": user["_id"], "email": body.email})
    return TokenResponse(access_token=token)


# ── Forest Health ─────────────────────────────────────────────────────────────
@router.post("/forest-health", response_model=ForestHealthResponse)
async def forest_health(
    body: ForestHealthRequest,
    current_user: dict = Depends(get_current_user),
):
    db = get_db()

    ndvi_series, source = get_ndvi_series(
        lat=body.lat,
        lon=body.lon,
        years=YEARS,
        gee_project=settings.GEE_PROJECT,
        service_account=settings.GEE_SERVICE_ACCOUNT,
        key_file=settings.GEE_KEY_FILE,
    )

    latest_ndvi   = ndvi_series[-1]["ndvi"]
    baseline_ndvi = ndvi_series[0]["ndvi"]
    ndvi_change   = round(latest_ndvi - baseline_ndvi, 4)
    status_str    = forest_status(latest_ndvi)
    alert         = ndvi_change < -0.10 or latest_ndvi < 0.30

    n_years = max(1, ndvi_series[-1]["year"] - ndvi_series[0]["year"])
    if latest_ndvi >= baseline_ndvi or baseline_ndvi <= 0:
        annual_loss_rate = 0.0
    else:
        compound_rate = 1.0 - (latest_ndvi / baseline_ndvi) ** (1.0 / n_years)
        annual_loss_rate = round(max(0.0, min(0.15, compound_rate)), 4)

    # Persist record
    record = {
        "_id":              str(uuid.uuid4()),
        "user_id":          current_user["user_id"],
        "lat":              body.lat,
        "lon":              body.lon,
        "ndvi_series":      ndvi_series,
        "latest_ndvi":      latest_ndvi,
        "status":           status_str,
        "ndvi_change":      ndvi_change,
        "annual_loss_rate": annual_loss_rate,
        "alert":            alert,
        "source":           source,
        "timestamp":        datetime.utcnow().isoformat(),
        "location": {
            "type":        "Point",
            "coordinates": [body.lon, body.lat],
        },
    }
    await db["forest_records"].insert_one(record)

    return ForestHealthResponse(
        lat=body.lat,
        lon=body.lon,
        ndvi_series=[NDVIPoint(**p) for p in ndvi_series],
        latest_ndvi=latest_ndvi,
        status=status_str,
        ndvi_change_2018=ndvi_change,
        annual_loss_rate=annual_loss_rate,
        deforestation_alert=alert,
        source=source,
    )


# ── Canopy Height ─────────────────────────────────────────────────────────────
@router.post("/canopy-height", response_model=CanopyHeightResponse)
async def canopy_height(
    body: CanopyHeightRequest,
    current_user: dict = Depends(get_current_user),
):
    height_m, source = get_canopy_height(
        lat=body.lat,
        lon=body.lon,
        gee_project=settings.GEE_PROJECT,
        service_account=settings.GEE_SERVICE_ACCOUNT,
        key_file=settings.GEE_KEY_FILE,
    )
    return CanopyHeightResponse(height_m=height_m, source=source)


# ── Fire Risk ─────────────────────────────────────────────────────────────────
@router.post("/fire-risk", response_model=FireRiskResponse)
async def fire_risk(
    body: FireRiskRequest,
    current_user: dict = Depends(get_current_user),
):
    db = get_db()

    # Approximate NDVI/NBR from location for feature completeness
    from .gee_client import _synthetic_ndvi
    ndvi = _synthetic_ndvi(body.lat, body.lon, datetime.utcnow().year)
    nbr  = ndvi * 0.9

    prob, model_used = predict_fire_risk(
        ndvi=ndvi, nbr=nbr,
        temp=body.temp, humidity=body.humidity,
        wind=body.wind, rain=body.rain, slope=body.slope,
    )
    level = risk_level(prob)
    recs  = RECOMMENDATIONS[level]

    pred = {
        "_id":        str(uuid.uuid4()),
        "user_id":    current_user["user_id"],
        "lat":        body.lat,
        "lon":        body.lon,
        "inputs":     body.model_dump(),
        "risk":       prob,
        "level":      level,
        "model":      model_used,
        "timestamp":  datetime.utcnow().isoformat(),
    }
    await db["predictions"].insert_one(pred)

    return FireRiskResponse(
        lat=body.lat,
        lon=body.lon,
        risk_probability=round(prob, 4),
        level=level,
        recommendations=recs,
        model_used=model_used,
    )


# ── Tree Analysis (Carbon & Oxygen) ───────────────────────────────────────────
@router.post("/tree-analysis", response_model=TreeAnalysisResponse)
async def tree_analysis(
    body: TreeAnalysisRequest,
    current_user: dict = Depends(get_current_user),
):
    result = tree_metrics(body.height_m, body.dbh_cm)
    return TreeAnalysisResponse(**result)


@router.post("/oxygen-forecast", response_model=OxygenForecastResponse)
async def oxygen_forecast(
    body: OxygenForecastRequest,
    current_user: dict = Depends(get_current_user),
):
    result = carbon_forecast(
        area_ha=body.area_ha,
        trees_per_ha=body.trees_per_ha,
        height_m=body.height_m,
        population=body.population,
        pop_growth=body.pop_growth,
        loss_rate=body.loss_rate,
        years=body.years,
    )
    return OxygenForecastResponse(
        series=[ForecastYearPoint(**p) for p in result["series"]],
        deficit_year=result["deficit_year"],
        note=result["note"],
    )


# ── History ───────────────────────────────────────────────────────────────────
@router.get("/history")
async def history(current_user: dict = Depends(get_current_user)):
    db          = get_db()
    user_id     = current_user["user_id"]
    records     = await db["forest_records"].find({"user_id": user_id}, limit=50)
    predictions = await db["predictions"].find({"user_id": user_id}, limit=50)

    # Strip internal _id if it's not serialisable
    def clean(docs):
        cleaned = []
        for d in docs:
            d.pop("_id", None)
            cleaned.append(d)
        return cleaned

    return {
        "forest_records": clean(records),
        "predictions":    clean(predictions),
    }
