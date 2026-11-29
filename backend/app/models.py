"""
app/models.py  –  Pydantic request / response schemas
"""
from __future__ import annotations
from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional


# ── Auth ──────────────────────────────────────────────────────────────────────
class RegisterRequest(BaseModel):
    name:     str
    email:    EmailStr
    password: str = Field(..., min_length=6)


class LoginRequest(BaseModel):
    email:    EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type:   str = "bearer"


# ── Forest Health ─────────────────────────────────────────────────────────────
class ForestHealthRequest(BaseModel):
    lat: float = Field(..., ge=-90,  le=90)
    lon: float = Field(..., ge=-180, le=180)


class NDVIPoint(BaseModel):
    year: int
    ndvi: float


class ForestHealthResponse(BaseModel):
    lat:                float
    lon:                float
    ndvi_series:        List[NDVIPoint]
    latest_ndvi:        float
    status:             str          # Healthy | Moderate | Stressed
    ndvi_change_2018:   float
    deforestation_alert: bool
    source:             str          # "GEE" | "synthetic"


# ── Fire Risk ─────────────────────────────────────────────────────────────────
class FireRiskRequest(BaseModel):
    lat:      float = Field(..., ge=-90,  le=90)
    lon:      float = Field(..., ge=-180, le=180)
    temp:     float = Field(..., ge=-50,  le=70,   description="°C")
    humidity: float = Field(..., ge=0,    le=100,  description="%")
    wind:     float = Field(..., ge=0,    le=200,  description="km/h")
    rain:     float = Field(..., ge=0,              description="mm/month")
    slope:    float = Field(..., ge=0,    le=90,   description="degrees")


class FireRiskResponse(BaseModel):
    lat:               float
    lon:               float
    risk_probability:  float          # 0-1
    level:             str            # Low | Medium | High
    recommendations:   List[str]
    model_used:        str            # "xgboost" | "heuristic"
