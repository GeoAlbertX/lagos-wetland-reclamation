## What's new in v1.1.0

- **Python package `lagos_wetland`**: class areas and the 2014–2025 change matrix using true pixel area, the Olofsson et al. (2014) stratified area estimator, and a Folium web-map builder. 10 unit tests run automatically on GitHub Actions.
- **Interactive web map** on GitHub Pages: https://geoalbertx.github.io/lagos-wetland-reclamation/
- **Independent Sentinel-2 check** of the 2025 map: 82 % agreement with Landsat; wetland conversion of 29–39 km² across sensors and map versions.
- **Runoff screening** (SCS Curve Number, HiHydroSoil): on converted land, a 100 mm storm now sheds about 74 mm of runoff, compared with 49 mm on former vegetation.
- **Urban heat** (Landsat surface temperature): filled wetland warmed about 2.7 °C more than intact wetland between the 2014 and 2025 dry seasons.

All results are first estimates. The independent 300-point stratified validation is in progress.

Preprint: https://doi.org/10.31223/X5Z82M
