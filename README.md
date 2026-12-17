# Lost wetlands, land reclamation and flood storage in Lagos (1986–2050)

[![tests](https://github.com/GeoAlbertX/lagos-wetland-reclamation/actions/workflows/tests.yml/badge.svg)](https://github.com/GeoAlbertX/lagos-wetland-reclamation/actions/workflows/tests.yml) [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24658032.svg)](https://doi.org/10.5281/zenodo.24658032) [![Preprint](https://img.shields.io/badge/EarthArXiv-preprint-blue)](https://doi.org/10.31223/X5Z82M) [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/GeoAlbertX/lagos-wetland-reclamation/blob/main/notebooks/reproduce_lagos_results.ipynb)

**Preprint:** Asikpo, A. Albert (2026). *Wetland and mangrove loss to built-up land and sand fill in Lagos State, Nigeria, 2014–2025: a first Random Forest estimate from Landsat 8/9.* EarthArXiv. https://doi.org/10.31223/X5Z82M (not yet peer-reviewed)

**Reproduce the results in your browser (Google Colab, nothing to install):** [notebooks/reproduce_lagos_results.ipynb](notebooks/reproduce_lagos_results.ipynb)

**Interactive web map (Folium, GitHub Pages):** https://geoalbertx.github.io/lagos-wetland-reclamation/

**Open data (STAC catalogue, Cloud-Optimized GeoTIFFs):** https://geoalbertx.github.io/lagos-wetland-reclamation/stac/catalog.json · [browse it in STAC Browser](https://radiantearth.github.io/stac-browser/#/external/geoalbertx.github.io/lagos-wetland-reclamation/stac/catalog.json)

**Interactive map (Earth Engine App):** compare 2014 and 2025 with a slider and see where wetland and water became built-up land or sand fill: https://shining-rampart-514608-s9.projects.earthengine.app/view/lagos-wetland-change

Asikpo A. Albert · Research in progress · Google Earth Engine, Landsat, Sentinel-2, Random Forest, Python

**Keywords:** land reclamation, wetland loss, mangroves, dredging, flood storage, land-use change, Random Forest, convolutional neural network, Google Earth Engine, openEO, Copernicus, Lagos Lagoon, urban flooding

**Status:** first 2025 land-cover map complete (86.8 % overall accuracy, kappa 0.83; see [results/2025_first_map.md](results/2025_first_map.md)). Maps for earlier years and the change analysis are under way.

## First result

![Land cover of Lagos State, 2025](results/figures/landcover_2025.png)

The first 2025 land-cover map, made from 267 hand-placed training points, reaches **86.8 % overall accuracy (kappa 0.83)**. Details, the confusion matrix and how the map was improved step by step are in [results/2025_first_map.md](results/2025_first_map.md). Areas are provisional until the independent validation is done.

---

## Why this study

Lagos has been filling its lagoon edges for decades. Mangroves, swamps and shallow lagoon water have been dredged over and built on, from small plots in Ikorodu and Lekki to Banana Island and Eko Atlantic. Flooding has worsened over the same period, and residents and the state government both blame reclamation. Yet nobody has measured how much flood storage the city has actually lost.

The [literature review](LITERATURE_REVIEW.md) found three problems with the existing evidence:

1. **The studies disagree.** One study found mangroves on the eastern lagoon fringe fell by 77 % between 1984 and 2006. Two statewide studies report wetland *gains* over similar periods, and several studies contain internal inconsistencies.
2. **Most are snapshots.** Published work compares two or three dates with different class definitions, and several studies report no accuracy assessment.
3. **The flood link is assumed, not measured.** No study converts lost wetland area into lost flood-storage volume, and the feedback loop in which flooding drives more land filling is known only from residents' accounts.

This study follows on from my [Lagos rainfall and flood-risk research](https://github.com/GeoAlbertX/climate-flood-research). Satellite measurements there showed that central Lagos was already built up by 2005, while built-up land in the Lekki–Ajah corridor rose from 16 % to 26 % and raised runoff there by about a third. Much of that edge growth is on wetland and lagoon fringe. This study maps where the growth went across Lagos, and what it removed.

## Research questions

| # | Question |
|---|---|
| RQ1 | How much wetland, mangrove and lagoon water was converted to built-up land or sand fill in Lagos between 1986 and 2025, where, and when? |
| RQ2 | How much flood-storage volume did that conversion remove, and with what uncertainty? |
| RQ3 | Is there measurable evidence of a feedback loop, i.e. are areas that flood more likely to be filled afterwards? |
| RQ4 | Under different planning scenarios, how much wetland and storage could remain by 2050, given projected sea-level rise and subsidence? |

## Data

All data are free.

| Data | Use | Source |
|---|---|---|
| Landsat 5, 7, 8 and 9 (Collection 2, Level 2) | Land-cover maps 1986–2025, 30 m | USGS, via Earth Engine |
| Sentinel-2 surface reflectance | 10 m maps for 2016–2025 | ESA Copernicus, via Earth Engine |
| JRC Global Surface Water v1.4 | Independent check of lagoon-water change, 1984–2021 | Pekel et al. (2016) |
| Global Mangrove Watch v3 | Check of mangrove extent, 1996–2020 | Bunting et al. |
| GHSL built-up surface (R2023A) | Built-up growth, consistent with the earlier flood-risk study | European Commission JRC |
| Copernicus DEM GLO-30 and FABDEM | Ground elevation for the storage calculation | ESA / University of Bristol |
| NASA/IPCC AR6 sea-level projections | Sea-level rise at Lagos to 2050 and 2100 | NASA Sea Level Change team |
| Sentinel-1 radar | Flood extent for recent events (feedback-loop test) | ESA Copernicus |

## Methods

1. **Land-cover mapping.** Dry-season (November–March) cloud-free composites for 1986, 2000, 2014 and 2025 (roughly evenly spaced, 11–14 years apart; 2014 rather than 2013 because Landsat 8 only began imaging in April 2013), classified with a Random Forest (300 trees) into water, wetland/mangrove, other vegetation, built-up and bare sand/fill. Inputs are the reflectance bands, NDVI, MNDWI, NDBI, elevation, and the year's greenest NDVI and its seasonal range, which help separate dry-season grassland from bare sand. Script: [`gee_wetland_change.js`](gee_wetland_change.js).
2. **Accuracy and area estimation.** A confusion matrix for each map, with producer's and user's accuracy, and stratified area estimates with 95 % confidence intervals following Olofsson et al. (2014), rather than raw pixel counts.
3. **Change detection.** From–to change matrices between epochs. LandTrendr on annual Landsat composites is used to date when each pixel was filled, which no published Lagos study has done.
4. **Lost flood storage.** For every pixel converted from wetland or water to fill or built-up:

   $$V = \sum \max\left(0,\; WL_{\text{ref}} - z_{\text{pre}}\right) \times A_{\text{pixel}}$$

   where $WL_{\text{ref}}$ is a reference lagoon water level and $z_{\text{pre}}$ is the ground level before filling. Because global DEMs have errors of one to two metres in flat coastal areas, the result is reported as a Monte Carlo distribution (median and 5–95 % range), not a single number.
5. **Feedback loop.** Flood extents mapped from Sentinel-1 for recent events are compared with later land-cover change, to test whether flooded wetland is more likely to be filled in the following years.
6. **Projection to 2050.** A land-change model (CA-Markov and an artificial neural network) is first validated by hindcasting 2014 → 2025 and reporting the Figure of Merit. It is then run under three scenarios: current trend, wetland protection, and continued megaproject reclamation. Results are combined with AR6 sea-level rise and published subsidence rates.

## Where machine learning is used

- **Random Forest** classification of every land-cover map, with variable importance reported.
- **Neural-network land-change modelling** for the 2050 scenarios.
- **Deep-learning comparison (done):** a small convolutional neural network (PyTorch) on 150 m × 150 m Sentinel-2 patches around the 267 training pins, tested against Random Forest with 10 × 5-fold and spatial cross-validation and McNemar tests. The CNN (83.1 %) equals a Random Forest given the same neighbourhood information (83.5 %, p = 0.91); both beat a single-pixel Random Forest (79.6 %), and the CNN is best on built-up and sand fill ([ai_demo](ai_demo/results.md)).

## Limitations

- Dredging volumes, permits and lagoon bathymetry are not publicly available, so dredging is inferred from visible change and water turbidity.
- Elevation models were acquired between 2010 and 2015, so ground level before filling has to be approximated for areas filled earlier.
- Landsat 7 images after 2003 have scan-line gaps and are used only to fill gaps in composites.
- A joint rainfall–tide flood analysis would need tide-gauge records that are not freely available.

## Python package: how to run

The [`lagos_wetland`](lagos_wetland/) package reproduces the map statistics and the web map from the exported GeoTIFFs in [`results/data`](results/data), with no Earth Engine account needed.

```bash
pip install -r requirements.txt

B=data/boundaries/lagos_state_geoboundaries.geojson   # Lagos State outline (geoBoundaries, CC BY 4.0)

# Area of each class in 2025 (km², true pixel area on the EPSG:4326 grid)
python -m lagos_wetland areas results/data/lagos_landcover_2025.tif $B

# 2014 -> 2025 change matrix and land that became built-up or sand fill
python -m lagos_wetland change results/data/lagos_landcover_2014.tif results/data/lagos_landcover_2025.tif $B

# Interactive Folium web map (writes docs/index.html, served by GitHub Pages)
python -m lagos_wetland webmap results/data/lagos_landcover_2014.tif results/data/lagos_landcover_2025.tif $B docs

# Cloud-Optimized GeoTIFFs + STAC catalogue (writes docs/stac/, served by GitHub Pages)
python -m lagos_wetland stac results/data/lagos_landcover_2014.tif results/data/lagos_landcover_2025.tif $B docs/stac

# Tests (synthetic maps, no download needed)
python -m unittest discover -s tests -v
```

| Module | What it does |
|---|---|
| `io.py` | Reads the land-cover GeoTIFFs and the Lagos boundary, and masks pixels outside Lagos (they are stored as 0) |
| `stats.py` | Class areas, from–to change matrix and conversion to built-up or sand fill, using each pixel's true area by latitude |
| `olofsson.py` | Stratified area estimate with a 95 % confidence interval (Olofsson et al. 2014), used by the validation |
| `webmap.py` | Self-contained Folium map: 2014 and 2025 land cover, three change layers, boundary, legend |
| `stac.py` | Cloud-Optimized GeoTIFFs (DEFLATE, 512 px tiles, mode overviews, colour table, nodata 255 outside Lagos) and a self-contained **STAC 1.0** catalogue (projection, raster and classification extensions), validated with PySTAC |

The package gives 38.9 km² of wetland/mangrove and 12.2 km² of open water becoming built-up or sand fill on the exported maps, matching the Earth Engine figures for the same maps. The preprint's ~33 km² comes from the in-script change table (a slightly different 2025 training split). The stratified validation will give the final estimate with a confidence interval.

## Progress

- [x] Literature review ([LITERATURE_REVIEW.md](LITERATURE_REVIEW.md))
- [x] Earth Engine classification script
- [x] Training data and land-cover map for 2025 (267 points; 86.8 % overall accuracy)
- [x] Land-cover map for 2014 (95.5 % overall accuracy) and first 2014 → 2025 change table ([results](results/2014_map_and_change.md))
- [x] Runoff screening, SCS Curve Number ([runoff](runoff/results_2026-12-11.md))
- [x] Independent Sentinel-2 check of the 2025 map ([sentinel2_check](sentinel2_check/results_2026-12-12.md))
- [x] Urban heat: Landsat surface temperature 2014 vs 2025. Filled wetland warmed about 2.7 °C more than intact wetland ([urban_heat](urban_heat/results_2026-12-12.md))
- [x] Python package, tests and Folium web map ([lagos_wetland](lagos_wetland/))
- [x] Maps published as Cloud-Optimized GeoTIFFs with a STAC catalogue ([docs/stac](docs/stac/catalog.json))
- [x] Sentinel-1 flood frequency, rainy seasons 2020–2025: reclaimed wetland still floods, about 4× the rate of other newly built land ([flood_s1](flood_s1/results_2026-12-12.md))
- [x] Colab notebook that reproduces the main results in the browser ([notebooks](notebooks/reproduce_lagos_results.ipynb))
- [x] Flood analysis reproduced on the Copernicus Data Space Ecosystem with openEO: reclaimed wetland floods 3.1× as often as converted vegetation (Earth Engine: about 4×) ([flood_s1](flood_s1/results_openeo_2026-12-17.md))
- [x] AI demo: CNN vs Random Forest on Sentinel-2 patches, with statistical tests ([ai_demo](ai_demo/results.md))
- [ ] Land-cover maps for 1986 and 2000
- [ ] Accuracy assessment and area estimates
- [ ] Change detection and dating of fill
- [ ] Lost-storage estimate
- [ ] Feedback-loop analysis
- [ ] 2050 scenarios
- [ ] Results and discussion

## How to cite

For the findings, cite the preprint:

> Asikpo, A. Albert (2026). Wetland and mangrove loss to built-up land and sand fill in Lagos State, Nigeria, 2014–2025: a first Random Forest estimate from Landsat 8/9. *EarthArXiv* (preprint). https://doi.org/10.31223/X5Z82M

For the code and data, cite the Zenodo archive: https://doi.org/10.5281/zenodo.24658032 (see [CITATION.cff](CITATION.cff)).

## Key references

- Obiefuna, J. N., Nwilo, P. C., Atagbaza, A. O. & Okolie, C. J. (2013). Spatial changes in the wetlands of Lagos/Lekki Lagoons of Lagos, Nigeria. *Journal of Sustainable Development* 6(7): 123–133. https://doi.org/10.5539/jsd.v6n7p123
- Aniramu, O., Iyanda, O. & Orimoogunje, O. (2026). Remote sensing and GIS-based modelling of land use dynamics and urban flood risk in Lagos megacity for future flood mitigation. *Scientific Reports* 16: 8125. https://doi.org/10.1038/s41598-026-38544-1
- Pekel, J.-F., Cottam, A., Gorelick, N. & Belward, A. S. (2016). High-resolution mapping of global surface water and its long-term changes. *Nature* 540: 418–422. https://doi.org/10.1038/nature20584
- Hawker, L., Uhe, P., Paulo, L., Sosa, J., Savage, J., Sampson, C. & Neal, J. (2022). A 30 m global map of elevation with forests and buildings removed. *Environmental Research Letters* 17: 024016. https://doi.org/10.1088/1748-9326/ac4d4f
- Olofsson, P., Foody, G. M., Herold, M., Stehman, S. V., Woodcock, C. E. & Wulder, M. A. (2014). Good practices for estimating area and assessing accuracy of land change. *Remote Sensing of Environment* 148: 42–57. https://doi.org/10.1016/j.rse.2014.02.015
- Worou, K., Fichefet, T. & Goosse, H. (2023). Future changes in the mean and variability of extreme rainfall indices over the Guinea coast and role of the Atlantic equatorial mode. *Weather and Climate Dynamics* 4: 511–530. https://doi.org/10.5194/wcd-4-511-2023

The full reference list, with each source marked by how well it was checked, is in the [literature review](LITERATURE_REVIEW.md#references).
