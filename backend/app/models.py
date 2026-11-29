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
    annual_loss_rate:   float        # Compound yearly loss rate [0, 0.15]
    deforestation_alert: bool
    source:             str          # "GEE" | "synthetic"


class CanopyHeightRequest(BaseModel):
    lat: float = Field(..., ge=-90,  le=90)
    lon: float = Field(..., ge=-180, le=180)


class CanopyHeightResponse(BaseModel):
    height_m: float
    source:   str                    # "GEE" | "synthetic"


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


# ── Tree Analysis / Carbon & Oxygen ──────────────────────────────────────────
class TreeAnalysisRequest(BaseModel):
    height_m: float = Field(..., gt=0, le=120, description="Tree height in metres")
    dbh_cm:   Optional[float] = Field(None, gt=0, le=500, description="Diameter at breast height in cm (optional)")


class TreeAnalysisResponse(BaseModel):
    height_m:           float
    dbh_cm:             float
    age_years:          float
    biomass_kg:         float
    carbon_kg:          float
    co2_stored_kg:      float
    o2_equivalent_kg:   float
    co2_absorbed_kg_yr: float
    o2_produced_kg_yr:  float


class OxygenForecastRequest(BaseModel):
    area_ha:       float = Field(..., gt=0,  description="Forest area in hectares")
    trees_per_ha:  float = Field(..., gt=0,  description="Average trees per hectare")
    height_m:      float = Field(..., gt=0,  le=120, description="Average tree height in metres")
    population:    float = Field(..., gt=0,  description="Current population served")
    pop_growth:    float = Field(0.012, ge=0, le=0.2, description="Annual population growth rate")
    loss_rate:     float = Field(0.02,  ge=0, le=1,   description="Annual forest area loss rate")
    years:         int   = Field(20,    ge=1, le=100, description="Forecast horizon in years")


class ForecastYearPoint(BaseModel):
    year:        int
    area_ha:     float
    trees:       int
    o2_supply_t: float
    o2_demand_t: float
    o2_deficit_t: float
    population:  int


class OxygenForecastResponse(BaseModel):
    series:       List[ForecastYearPoint]
    deficit_year: Optional[int]
    note:         str
