"""Sentinel-1 flood frequency for Lagos State on the Copernicus Data Space Ecosystem (openEO).

Independent re-run of gee_s1_flood_frequency.js on Copernicus's own platform:
  * Sentinel-1 GRD, IW, VV, descending orbit, sigma0 backscatter (CDSE sar_backscatter), in dB,
    3x3 mean filter against speckle (GEE used a 3x3 focal median)
  * dry-season reference = median of Dec-Feb scenes (2020/21 ... 2024/25)
  * rainy seasons Jun-Oct 2020-2025: a pixel-scene is "flooded" if VV < -18 dB
    AND at least 3 dB darker than the dry reference
  * output GeoTIFF bands: flooded (number of flooded scenes), n (number of valid scenes)

Statistics per land-cover change class are computed locally by openeo_compare.py
against the project's 2014/2025 land-cover COGs (docs/stac).

Usage:
  python flood_s1/openeo_s1_flood_frequency.py --test     # tiny area, 1 season, synchronous
  python flood_s1/openeo_s1_flood_frequency.py            # full Lagos State, batch job
Login: the first run prints a link and a code; open the link, sign in to your
Copernicus Data Space account and enter the code (the client then remembers you).
"""
import argparse
from pathlib import Path

import openeo

BACKEND = "openeo.dataspace.copernicus.eu"
LAGOS = {"west": 2.70, "south": 6.36, "east": 4.36, "north": 6.71, "crs": "EPSG:4326"}
TEST = {"west": 3.55, "south": 6.42, "east": 3.62, "north": 6.47, "crs": "EPSG:4326"}  # Lekki
OUT = Path(__file__).parent / "openeo_output"


def s1_db(con, extent, start, end):
    cube = con.load_collection(
        "SENTINEL1_GRD",
        spatial_extent=extent,
        temporal_extent=[start, end],
        bands=["VV"],
        properties={"sat:orbit_state": lambda v: v == "DESCENDING"},
    )
    cube = cube.sar_backscatter(coefficient="sigma0-ellipsoid")
    db = cube.apply(lambda x: 10 * x.log(base=10))
    # 3x3 smoothing against speckle (the GEE script used a 3x3 focal median)
    return db.apply_kernel(kernel=[[1, 1, 1], [1, 1, 1], [1, 1, 1]], factor=1 / 9)


def build(con, extent, years):
    # dry-season reference: median of each Dec-Feb season, then median across seasons
    dry_all = s1_db(con, extent, f"{years[0]}-12-01", f"{years[-1]}-03-01")
    intervals = [[f"{y}-12-01", f"{y + 1}-03-01"] for y in years[:-1]]
    dry = dry_all.aggregate_temporal(intervals=intervals, reducer="median").reduce_dimension("t", reducer="median")
    total = None
    for y in years:
        wet = s1_db(con, extent, f"{y}-06-01", f"{y}-11-01")
        diff = wet.merge_cubes(dry, overlap_resolver="subtract")  # wet - dry (broadcast over t)
        flooded = ((wet < -18) * 1.0) * ((diff < -3) * 1.0)
        fl = flooded.reduce_dimension("t", reducer="sum").rename_labels("bands", ["flooded"])
        n = wet.reduce_dimension("t", reducer="count").rename_labels("bands", ["n"])
        year = fl.merge_cubes(n)
        total = year if total is None else total.merge_cubes(year, overlap_resolver="sum")
    return total.resample_spatial(resolution=30, projection=32631)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    con = openeo.connect(BACKEND).authenticate_oidc()
    if a.test:
        cube = build(con, TEST, [2024, 2025])
        cube.download(OUT / "test_lekki.tif", format="GTiff")
        print("saved", OUT / "test_lekki.tif")
    else:
        cube = build(con, LAGOS, list(range(2020, 2026)))
        job = cube.create_job(title="Lagos S1 flood frequency 2020-2025", out_format="GTiff")
        job.start_and_wait()
        job.get_results().download_files(OUT)
        print("saved to", OUT)


if __name__ == "__main__":
    main()
