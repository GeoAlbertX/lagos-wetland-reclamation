"""Writes reproduce_lagos_results.ipynb (plain JSON, no Jupyter needed to build it)."""
import json
from pathlib import Path

REPO = "GeoAlbertX/lagos-wetland-reclamation"
COLAB = f"https://colab.research.google.com/github/{REPO}/blob/main/notebooks/reproduce_lagos_results.ipynb"

cells = []


def md(text):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": text.strip("\n").splitlines(True)})


def code(text):
    cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                  "source": text.strip("\n").splitlines(True)})


md(f"""
# Where did Lagos' wetlands go? Reproduce the results in 5 minutes

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)]({COLAB})

**Asikpo A. Albert** · [Preprint (EarthArXiv)](https://doi.org/10.31223/X5Z82M) · [Code and data (Zenodo)](https://doi.org/10.5281/zenodo.24658032) · [Web map](https://geoalbertx.github.io/lagos-wetland-reclamation/)

This notebook runs in your browser, with nothing to install. It uses the 30 m land-cover maps of Lagos State for **2014** and **2025** (Landsat 8/9, Random Forest in Google Earth Engine) to:

1. measure how much land is in each class,
2. find out what turned into **built-up land or sand fill** between 2014 and 2025, especially **wetland and mangrove**,
3. read the maps straight from the cloud (Cloud-Optimized GeoTIFF + STAC), and
4. show how the **stratified validation** turns a map count into an area with a confidence interval.

Click **Runtime → Run all**, or run the cells one by one with **Shift + Enter**.

> The numbers are first estimates. An independent 300-point stratified validation is in progress.
""")

md("## 1. Get the code and data")
code("""
# Download the project (about 3 MB) and install the small Python package it contains
!git clone --depth 1 https://github.com/GeoAlbertX/lagos-wetland-reclamation.git
%cd lagos-wetland-reclamation
!pip -q install -r requirements.txt
""")

md("""
## 2. The maps and their classes

Each pixel is 30 m × 30 m and has one of five classes. Pixels outside Lagos State are removed with the state boundary (geoBoundaries).
""")
code("""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

from lagos_wetland import (CLASS_NAMES, CLASS_COLOURS, read_landcover, load_boundary, boundary_mask,
                           class_areas_km2, change_matrix_km2, conversion_to_urban_km2)

lc2014 = read_landcover("results/data/lagos_landcover_2014.tif")
lc2025 = read_landcover("results/data/lagos_landcover_2025.tif")
lagos = load_boundary("data/boundaries/lagos_state_geoboundaries.geojson")
inside = boundary_mask(lagos, lc2014)

print("Grid:", lc2014.shape, "pixels |", lc2014.crs)
print(CLASS_NAMES)
""")
code("""
cmap = ListedColormap([CLASS_COLOURS[k] for k in range(5)])
fig, axes = plt.subplots(2, 1, figsize=(14, 6.5))
for ax, lc, year in zip(axes, (lc2014, lc2025), (2014, 2025)):
    img = np.where(inside, lc.data, np.nan)[::4, ::4]          # every 4th pixel, for speed
    ax.imshow(img, cmap=cmap, vmin=-0.5, vmax=4.5, interpolation="nearest")
    ax.set_title(f"Lagos State land cover, {year}")
    ax.axis("off")
fig.legend(handles=[Patch(color=CLASS_COLOURS[k], label=v) for k, v in CLASS_NAMES.items()],
           loc="lower center", ncol=5, frameon=False)
plt.tight_layout(rect=(0, 0.06, 1, 1))
plt.show()
""")

md("""
## 3. How much land is in each class?

Areas use each pixel's true size, which shrinks slightly with latitude on this longitude–latitude grid. This is more accurate than "number of pixels × 900 m²".

Note: the wetland class grows overall because some land mapped as vegetation in 2014 was mapped as wetland in 2025 (seasonal wetness and classification differences). The study therefore focuses on wetland that became **built-up land or sand fill**, a one-way physical change.
""")
code("""
import pandas as pd
areas = pd.DataFrame({"2014 (km²)": class_areas_km2(lc2014, inside),
                      "2025 (km²)": class_areas_km2(lc2025, inside)})
areas["change (km²)"] = areas["2025 (km²)"] - areas["2014 (km²)"]
areas.round(1)
""")

md("""
## 4. What became built-up land or sand fill?

The change matrix shows, for every 2014 class (rows), what it had become by 2025 (columns).
""")
code("""
change = change_matrix_km2(lc2014, lc2025, inside)
change.round(1)
""")
code("""
urban = conversion_to_urban_km2(lc2014, lc2025, inside)
print("Became built-up or sand fill, 2014–2025 (km²):")
print(urban.round(1).to_string())
print(f"\\nWetland and mangrove lost to built-up land or fill: about {urban['Wetland / mangrove']:.0f} km²")
""")

md("""
## 5. Read the maps straight from the cloud (Cloud-Optimized GeoTIFF + STAC)

The maps are also published as **Cloud-Optimized GeoTIFFs** with a **STAC** catalogue, the open standards used by NASA, ESA and Microsoft Planetary Computer. A COG lets you read just the part you need over the internet. Here we read only the **Lekki** area, without downloading the whole file.
""")
code("""
import json, urllib.request
import rasterio
from rasterio.windows import from_bounds

BASE = "https://geoalbertx.github.io/lagos-wetland-reclamation/stac/"
item = json.load(urllib.request.urlopen(BASE + "lagos-landcover/lagos-landcover-2025/lagos-landcover-2025.json"))
print("STAC item:", item["id"], "|", item["properties"]["start_datetime"][:10], "to", item["properties"]["end_datetime"][:10])
cog_url = BASE + "lagos-landcover/lagos-landcover-2025/" + item["assets"]["data"]["href"].lstrip("./")

lekki = (3.45, 6.40, 3.65, 6.48)                       # lon/lat box around Lekki
with rasterio.open(cog_url) as src:
    window = from_bounds(*lekki, transform=src.transform)
    sub = src.read(1, window=window)
print("Read", sub.shape, "pixels from the cloud file")

plt.figure(figsize=(12, 5))
plt.imshow(np.where(sub == 255, np.nan, sub), cmap=cmap, vmin=-0.5, vmax=4.5, interpolation="nearest")
plt.title("Lekki, 2025: read directly from the Cloud-Optimized GeoTIFF")
plt.axis("off"); plt.show()
""")

md("""
## 6. From a map count to an area with a confidence interval

Every map has errors, so counting pixels is only a first estimate. Good practice (Olofsson et al. 2014) is to check a **stratified random sample** of points against high-resolution imagery, then correct the area and give a **95 % confidence interval**.

The cell below shows how the estimator works on a **small made-up sample**, for illustration only. The real 300-point validation is in progress.
""")
code("""
from lagos_wetland.olofsson import stratified_area

# Illustration only (made-up labels): two strata, "mapped as converted wetland" and "everything else"
strata = np.array([0] * 50 + [1] * 250)              # which stratum each sample point fell in
truth = np.r_[np.ones(42), np.zeros(8),              # 42 of 50 points in the converted stratum really are converted
              np.ones(1), np.zeros(249)]             # 1 of 250 elsewhere was missed by the map
strata_area = {0: urban["Wetland / mangrove"], 1: float(areas["2025 (km²)"].sum()) - urban["Wetland / mangrove"]}
est, ci = stratified_area(strata, truth, strata_area)
print(f"Illustrative estimate: {est:.1f} ± {ci:.1f} km² (95 % CI)")
""")

md("""
## 7. Explore the interactive map

The cell below builds the same interactive map that is published at https://geoalbertx.github.io/lagos-wetland-reclamation/ . Use the layer button (top right) to switch between 2014, 2025 and the change layers.
""")
code("""
from IPython.display import IFrame
from lagos_wetland.webmap import build_webmap

feature = {"type": "Feature", "properties": {}, "geometry": lagos}
path = build_webmap(lc2014, lc2025, feature, inside, "notebook_map",
                    stats_text=f"Wetland/mangrove to built-up or fill, 2014–2025: about {urban['Wetland / mangrove']:.0f} km² (provisional)")
IFrame(str(path), width="100%", height=550)
""")

md("""
## Learn more and cite

- **Preprint:** Asikpo, A. Albert (2026). *Wetland and mangrove loss to built-up land and sand fill in Lagos State, Nigeria, 2014–2025: a first Random Forest estimate from Landsat 8/9.* EarthArXiv. https://doi.org/10.31223/X5Z82M
- **Code and data:** https://doi.org/10.5281/zenodo.24658032
- **More results in the repository:** runoff (`runoff/`), Sentinel-2 check (`sentinel2_check/`), urban heat (`urban_heat/`).

Questions or ideas? Open an issue on [GitHub](https://github.com/GeoAlbertX/lagos-wetland-reclamation).
""")

nb = {"cells": cells, "metadata": {"colab": {"provenance": []},
                                   "kernelspec": {"display_name": "Python 3", "name": "python3"},
                                   "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 4}
out = Path(__file__).with_name("reproduce_lagos_results.ipynb")
out.write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
print("wrote", out)
