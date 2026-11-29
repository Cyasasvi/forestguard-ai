"""
app/carbon.py  –  Tree height, age, biomass, CO₂ and O₂ calculations
=====================================================================
Growth model:  Chapman-Richards
Allometry:     Chave et al. 2014 (pantropical)
"""
from __future__ import annotations
import math
from typing import Optional, List, Dict, Any

# ── Chapman-Richards growth parameters (generic tropical broadleaf) ───────────
HMAX = 35.0     # asymptotic height (m)
K    = 0.05     # growth rate
P    = 1.5      # shape exponent

# ── Height–DBH allometry  H = 1.3 + A·D^B ────────────────────────────────────
A_HD = 2.0
B_HD = 0.6

# ── O₂ consumption per person per year ────────────────────────────────────────
O2_KG_PER_PERSON_PER_DAY = 0.84          # ~840 g/day (avg adult)


# ── Growth functions ──────────────────────────────────────────────────────────

def height_from_age(age: float) -> float:
    """Chapman-Richards: H = HMAX * (1 - exp(-K*age))^P"""
    return HMAX * (1.0 - math.exp(-K * age)) ** P


def age_from_height(h: float) -> float:
    """Inverse Chapman-Richards – solve for age given height."""
    h = max(0.01, min(h, HMAX * 0.9999))
    ratio = h / HMAX
    return -math.log(1.0 - ratio ** (1.0 / P)) / K


def dbh_from_height(h: float) -> float:
    """Invert H = 1.3 + A·D^B  →  D = ((H-1.3)/A)^(1/B) [cm]"""
    if h <= 1.3:
        return 1.0           # seedling
    return ((h - 1.3) / A_HD) ** (1.0 / B_HD)


# ── Biomass & carbon ─────────────────────────────────────────────────────────

def agb_kg(dbh_cm: float, h_m: float, rho: float = 0.6) -> float:
    """
    Above-ground biomass (kg) using Chave et al. 2014 pantropical equation:
      AGB = 0.0673 * (ρ · D² · H)^0.976
    """
    return 0.0673 * (rho * dbh_cm ** 2 * h_m) ** 0.976


def _carbon_co2_o2(biomass_kg: float) -> tuple[float, float, float]:
    """Return (carbon_kg, CO2_kg_stored, O2_kg_equivalent)."""
    carbon = biomass_kg * 0.47
    co2    = carbon * (44.0 / 12.0)
    o2     = co2 * (32.0 / 44.0)
    return carbon, co2, o2


# ── Public: single-tree metrics ───────────────────────────────────────────────

def tree_metrics(height_m: float, dbh_cm: Optional[float] = None) -> Dict[str, Any]:
    """
    Full metric snapshot for one tree at its current height.
    If *dbh_cm* is not given it is estimated from height.
    Annual rates are based on the biomass gain over the next one-year period.
    """
    if dbh_cm is None:
        dbh_cm = dbh_from_height(height_m)

    age    = age_from_height(height_m)
    bio    = agb_kg(dbh_cm, height_m)
    carbon, co2_stored, o2_equiv = _carbon_co2_o2(bio)

    # Next-year biomass to get annual rates
    age_next    = age + 1.0
    h_next      = height_from_age(age_next)
    dbh_next    = dbh_from_height(h_next)
    bio_next    = agb_kg(dbh_next, h_next)
    delta_bio   = max(0.0, bio_next - bio)
    _, co2_yr, o2_yr = _carbon_co2_o2(delta_bio)

    return {
        "height_m":            round(height_m, 2),
        "dbh_cm":              round(dbh_cm, 2),
        "age_years":           round(age, 1),
        "biomass_kg":          round(bio, 2),
        "carbon_kg":           round(carbon, 2),
        "co2_stored_kg":       round(co2_stored, 2),
        "o2_equivalent_kg":    round(o2_equiv, 2),
        "co2_absorbed_kg_yr":  round(co2_yr, 2),
        "o2_produced_kg_yr":   round(o2_yr, 2),
    }


# ── Public: O₂ supply-vs-demand forecast ─────────────────────────────────────

def forecast(
    area_ha: float,
    trees_per_ha: float,
    height_m: float,
    population: float,
    pop_growth: float = 0.012,
    loss_rate: float  = 0.02,
    years: int        = 20,
    start_year: int   = 2026,
) -> Dict[str, Any]:
    """
    Year-by-year projection of O₂ supply from a forest stand
    vs. O₂ demand from a growing population.
    """
    age0        = age_from_height(height_m)
    total_trees = area_ha * trees_per_ha
    pop         = float(population)
    area        = float(area_ha)

    series: List[Dict[str, Any]] = []
    deficit_year: Optional[int]  = None

    for i in range(years + 1):
        yr  = start_year + i
        age = age0 + i

        # Current-year per-tree metrics
        h    = height_from_age(age)
        d    = dbh_from_height(h)
        bio  = agb_kg(d, h)

        # Next-year per-tree biomass gain → annual O₂ production
        h1   = height_from_age(age + 1)
        d1   = dbh_from_height(h1)
        bio1 = agb_kg(d1, h1)
        delta = max(0.0, bio1 - bio)
        _, _, o2_per_tree = _carbon_co2_o2(delta)

        # Total O₂ supply (tonnes)
        n_trees   = total_trees * (1 - loss_rate) ** i
        cur_area  = area * (1 - loss_rate) ** i
        o2_supply = (o2_per_tree * n_trees) / 1000.0   # kg → tonnes

        # O₂ demand (tonnes)
        cur_pop   = pop * (1 + pop_growth) ** i
        o2_demand = (cur_pop * O2_KG_PER_PERSON_PER_DAY * 365) / 1000.0

        o2_deficit = o2_demand - o2_supply

        if deficit_year is None and o2_deficit > 0:
            deficit_year = yr

        series.append({
            "year":        yr,
            "area_ha":     round(cur_area, 1),
            "trees":       int(round(n_trees)),
            "o2_supply_t": round(o2_supply, 2),
            "o2_demand_t": round(o2_demand, 2),
            "o2_deficit_t": round(o2_deficit, 2),
            "population":  int(round(cur_pop)),
        })

    return {
        "series":       series,
        "deficit_year": deficit_year,
        "note":         "Growth parameters (Chapman-Richards, Chave 2014) are generic placeholders – replace with species-specific allometry for operational use.",
    }
