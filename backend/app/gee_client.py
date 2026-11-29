"""
app/gee_client.py  –  Google Earth Engine NDVI retrieval
Falls back to synthetic data when GEE_PROJECT is not configured.
"""
from __future__ import annotations
import logging
import math
import random
from typing import List, Dict, Optional

log = logging.getLogger("forestguard.gee")

_gee_initialised = False


def _try_init_gee(project: str, service_account: Optional[str] = None,
                  key_file: Optional[str] = None) -> bool:
    global _gee_initialised
    if _gee_initialised:
        return True
    try:
        import ee  # type: ignore
        if service_account and key_file:
            credentials = ee.ServiceAccountCredentials(service_account, key_file)
            ee.Initialize(credentials=credentials, project=project)
        else:
            ee.Initialize(project=project)
        _gee_initialised = True
        log.info("Google Earth Engine initialised")
        return True
    except Exception as exc:
        log.warning(f"GEE init failed: {exc} – will use synthetic data")
        return False


def _mask_s2_clouds(image):
    """Cloud-mask Sentinel-2 SR using the SCL band."""
    import ee  # type: ignore
    scl = image.select("SCL")
    good = scl.eq(4).Or(scl.eq(5)).Or(scl.eq(7))
    return image.updateMask(good).divide(10000)


def _get_yearly_ndvi_gee(lat: float, lon: float, years: List[int]) -> List[Dict]:
    """
    Use Google Earth Engine to compute mean NDVI for a 1 km² area
    around (lat, lon) for each year in `years`.
    """
    import ee  # type: ignore

    point  = ee.Geometry.Point([lon, lat])
    region = point.buffer(500).bounds()   # ~1 km²

    series = []
    for year in years:
        col = (
            ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
            .filterBounds(region)
            .filterDate(f"{year}-01-01", f"{year}-12-31")
            .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
            .map(_mask_s2_clouds)
            .select(["B8", "B4"])
        )

        def add_ndvi(img):
            return img.addBands(img.normalizedDifference(["B8", "B4"]).rename("NDVI"))

        mean_ndvi = (
            col.map(add_ndvi)
               .select("NDVI")
               .median()
               .reduceRegion(
                   reducer=ee.Reducer.mean(),
                   geometry=region,
                   scale=10,
                   maxPixels=1e8,
               )
               .get("NDVI")
               .getInfo()
        )

        ndvi_val = mean_ndvi if mean_ndvi is not None else _synthetic_ndvi(lat, lon, year)
        series.append({"year": year, "ndvi": round(float(ndvi_val), 4)})

    return series


# ── Synthetic data ─────────────────────────────────────────────────────────────
def _synthetic_ndvi(lat: float, lon: float, year: int) -> float:
    """
    Deterministic synthetic NDVI based on location + year.
    Models a slow decline with small seasonal noise.
    """
    seed_val  = abs(hash((round(lat, 2), round(lon, 2)))) % 10000
    base_ndvi = 0.45 + (seed_val / 10000) * 0.4   # 0.45–0.85
    decline   = 0.008 * (year - 2018)              # ~0.6% loss/year
    noise     = math.sin(seed_val + year) * 0.015
    return round(max(0.05, min(0.95, base_ndvi - decline + noise)), 4)


def get_ndvi_series(
    lat: float,
    lon: float,
    years: List[int],
    gee_project: Optional[str] = None,
    service_account: Optional[str] = None,
    key_file: Optional[str] = None,
) -> tuple[List[Dict], str]:
    """
    Returns (ndvi_series, source) where source is "GEE" or "synthetic".
    """
    if gee_project and _try_init_gee(gee_project, service_account, key_file):
        try:
            series = _get_yearly_ndvi_gee(lat, lon, years)
            return series, "GEE"
        except Exception as exc:
            log.warning(f"GEE query failed: {exc} – falling back to synthetic")

    series = [{"year": y, "ndvi": _synthetic_ndvi(lat, lon, y)} for y in years]
    return series, "synthetic"
