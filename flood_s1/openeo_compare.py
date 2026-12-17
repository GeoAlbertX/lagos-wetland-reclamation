"""Compare the Copernicus (openEO) Sentinel-1 flood frequency with the Earth Engine results.

Reads flood_s1/openeo_output/*.tif (bands: flooded, n), resamples it (nearest) onto the
project's 2014/2025 land-cover grid (docs/stac COGs) and reports, per land-cover
transition: area, mean flood frequency, share ever flooded, share flooded in >= 10 % of scenes.
Pixels mapped as water (class 0) in 2014 or 2025 are excluded, as in the GEE script.
(The GEE run also masked JRC permanent water > 50 %; that layer is not used here.)

  python flood_s1/openeo_compare.py [path/to/openeo_result.tif]
"""
import glob
import sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import Resampling, reproject

ROOT = Path(__file__).resolve().parents[1]
NAMES = {0: "Water", 1: "Wetland/mangrove", 2: "Vegetation", 3: "Built-up", 4: "Sand/fill"}
ROWS = [
    ("Stable wetland/mangrove", 1, 1), ("Stable vegetation", 2, 2),
    ("Stable built-up", 3, 3), ("Stable sand/fill", 4, 4),
    ("Wetland -> Built-up", 1, 3), ("Wetland -> Sand/fill", 1, 4),
    ("Vegetation -> Built-up", 2, 3), ("Vegetation -> Sand/fill", 2, 4),
]
# Earth Engine results (flood_s1/results_2026-12-12.md): mean freq %, ever %, often %
GEE = {
    "Stable wetland/mangrove": (2.5, 15.6, 8.0), "Stable vegetation": (0.0, 0.1, 0.0),
    "Stable built-up": (0.0, 0.2, 0.0), "Stable sand/fill": (0.2, 5.9, 0.2),
    "Wetland -> Built-up": (0.2, 3.7, 0.8), "Wetland -> Sand/fill": (0.5, 10.1, 1.8),
    "Vegetation -> Built-up": (0.0, 0.7, 0.1), "Vegetation -> Sand/fill": (0.1, 1.5, 0.1),
}


def main():
    src_path = sys.argv[1] if len(sys.argv) > 1 else sorted(
        p for p in glob.glob(str(ROOT / "flood_s1/openeo_output/*.tif")) if "test" not in p)[0]
    lc = {}
    for y in (2014, 2025):
        with rasterio.open(ROOT / f"docs/stac/lagos-landcover/lagos-landcover-{y}/lagos-landcover-{y}.tif") as r:
            lc[y] = r.read(1)
            prof, transform, crs = r.profile, r.transform, r.crs
    h, w = lc[2014].shape
    with rasterio.open(src_path) as s:
        out = np.full((2, h, w), np.nan, dtype="float32")
        for b in (1, 2):
            reproject(rasterio.band(s, b), out[b - 1], dst_transform=transform, dst_crs=crs,
                      resampling=Resampling.nearest, dst_nodata=np.nan)
    flooded, n = out
    lat = transform.f + transform.e * (np.arange(h) + 0.5)
    px_km2 = (abs(transform.a) * 111.32) * (abs(transform.e) * 110.57) * np.cos(np.radians(lat))
    area = np.repeat(px_km2[:, None], w, axis=1)
    valid = (lc[2014] != 255) & (lc[2025] != 255) & (lc[2014] != 0) & (lc[2025] != 0) & (n > 0)
    freq = np.where(valid, flooded / np.where(n > 0, n, 1), np.nan)
    print(f"source: {Path(src_path).name}; median scenes per pixel: {np.nanmedian(n[valid]):.0f}")
    print("| class | km2 | mean freq % (CDSE / GEE) | ever flooded % (CDSE / GEE) | >=10 % of scenes (CDSE / GEE) |")
    print("|---|---|---|---|---|")
    res = {}
    for name, a, b in ROWS:
        m = valid & (lc[2014] == a) & (lc[2025] == b)
        A = area[m].sum()
        if A == 0:
            continue
        wts = area[m]
        mf = 100 * np.sum(freq[m] * wts) / A
        ever = 100 * np.sum(wts[flooded[m] > 0]) / A
        often = 100 * np.sum(wts[freq[m] >= 0.1]) / A
        res[name] = (A, mf, ever, often)
        g = GEE[name]
        print(f"| {name} | {A:,.1f} | {mf:.1f} / {g[0]:.1f} | {ever:.1f} / {g[1]:.1f} | {often:.1f} / {g[2]:.1f} |")
    # reclaimed wetland vs vegetation converted
    def ever_of(names):
        A = sum(res[k][0] for k in names)
        return sum(res[k][0] * res[k][2] for k in names) / A, A
    rw, rwa = ever_of(["Wetland -> Built-up", "Wetland -> Sand/fill"])
    vg, vga = ever_of(["Vegetation -> Built-up", "Vegetation -> Sand/fill"])
    print(f"\nReclaimed wetland ({rwa:.1f} km2): {rw:.1f} % ever flooded (GEE 4.7 %)")
    print(f"Vegetation converted ({vga:.1f} km2): {vg:.1f} % ever flooded (GEE 1.1 %)")
    print(f"Ratio: {rw / vg:.1f}x (GEE ~4x)")


if __name__ == "__main__":
    main()
