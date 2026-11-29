"""
gee/export_sentinel.py
Google Earth Engine script: cloud-masked Sentinel-2 SR composites
Computes yearly NDVI, EVI, NBR for 2018-2026 over a configurable AOI
and exports to Google Drive.

Requirements:
    pip install earthengine-api
    earthengine authenticate
"""

import ee
import sys

# ── Configuration ─────────────────────────────────────────────────────────────
GEE_PROJECT = "your-gee-project-id"          # override with actual project

# Default AOI: Nilgiris, Tamil Nadu, India
DEFAULT_AOI = ee.Geometry.Rectangle([76.4, 11.0, 77.2, 11.8])

DRIVE_FOLDER  = "ForestGuard_Exports"
SCALE_METERS  = 30
CRS           = "EPSG:4326"
YEARS         = list(range(2018, 2027))


# ── Sentinel-2 cloud masking (using SCL band) ─────────────────────────────────
def mask_s2_clouds(image: ee.Image) -> ee.Image:
    """
    Mask clouds/cirrus/snow/water using the Scene Classification Layer (SCL).
    SCL classes kept: 4=Vegetation, 5=Not-vegetated, 6=Water (optional),
                      7=Unclassified, 11=Snow (optional)
    We keep 4 and 5 and reject everything else.
    """
    scl = image.select("SCL")
    # 4 = vegetation, 5 = bare soil – these are "clear land" pixels
    good_pixels = scl.eq(4).Or(scl.eq(5)).Or(scl.eq(7))
    return image.updateMask(good_pixels).divide(10000)   # scale to [0,1]


def get_s2_collection(year: int, aoi: ee.Geometry) -> ee.ImageCollection:
    start = f"{year}-01-01"
    end   = f"{year}-12-31"
    return (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filterDate(start, end)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
        .map(mask_s2_clouds)
    )


# ── Index computation ─────────────────────────────────────────────────────────
def add_ndvi(image: ee.Image) -> ee.Image:
    ndvi = image.normalizedDifference(["B8", "B4"]).rename("NDVI")
    return image.addBands(ndvi)


def add_evi(image: ee.Image) -> ee.Image:
    nir   = image.select("B8")
    red   = image.select("B4")
    blue  = image.select("B2")
    evi   = nir.subtract(red).divide(
                nir.add(red.multiply(6)).subtract(blue.multiply(7.5)).add(1)
            ).multiply(2.5).rename("EVI")
    return image.addBands(evi)


def add_nbr(image: ee.Image) -> ee.Image:
    nbr = image.normalizedDifference(["B8", "B12"]).rename("NBR")
    return image.addBands(nbr)


def compute_composite(year: int, aoi: ee.Geometry) -> ee.Image:
    col = (
        get_s2_collection(year, aoi)
        .map(add_ndvi)
        .map(add_evi)
        .map(add_nbr)
    )
    # Median composite to reduce cloud/shadow residuals
    composite = col.select(["NDVI", "EVI", "NBR"]).median().clip(aoi)
    return composite.set("year", year)


# ── Export ────────────────────────────────────────────────────────────────────
def export_year(year: int, aoi: ee.Geometry, folder: str = DRIVE_FOLDER):
    composite = compute_composite(year, aoi)
    task = ee.batch.Export.image.toDrive(
        image       = composite,
        description = f"ForestGuard_S2_{year}",
        folder      = folder,
        fileNamePrefix = f"sentinel2_ndvi_evi_nbr_{year}",
        region      = aoi,
        scale       = SCALE_METERS,
        crs         = CRS,
        maxPixels   = 1e10,
    )
    task.start()
    print(f"[GEE] Export task started for {year}: {task.id}")
    return task


def main(aoi: ee.Geometry = None, years=None, folder: str = DRIVE_FOLDER):
    ee.Initialize(project=GEE_PROJECT)
    aoi   = aoi or DEFAULT_AOI
    years = years or YEARS

    tasks = []
    for yr in years:
        t = export_year(yr, aoi, folder)
        tasks.append(t)

    print(f"\n[GEE] {len(tasks)} export tasks submitted.")
    print("Monitor progress at: https://code.earthengine.google.com/tasks")
    return tasks


if __name__ == "__main__":
    # Optional CLI override: python export_sentinel.py 2020 2021 2022
    custom_years = [int(y) for y in sys.argv[1:]] if len(sys.argv) > 1 else None
    main(years=custom_years)
