# Sentinel-1 flood frequency on Copernicus Data Space (openEO): results (17 Dec 2026)

Independent re-run of the Earth Engine flood analysis (`results_2026-12-12.md`) on the Copernicus Data Space Ecosystem with openEO (`openeo_s1_flood_frequency.py`, batch job j-261217191827437d98eafb570119b8dc; comparison: `openeo_compare.py`).

Same rule: VV < -18 dB and at least 3 dB darker than the dry-season (Dec-Feb) median; rainy seasons Jun-Oct 2020-2025; descending orbit; 3x3 speckle filter; 30 m. Median **76 scenes per pixel** (same as Earth Engine). Pixels mapped as water in 2014 or 2025 are excluded.

| class | km2 | mean freq % (CDSE / GEE) | ever flooded % (CDSE / GEE) | >=10 % of scenes (CDSE / GEE) |
|---|---|---|---|---|
| Stable wetland/mangrove | 202.9 | 3.2 / 2.5 | 18.3 / 15.6 | 9.3 / 8.0 |
| Stable vegetation | 1,117.9 | 0.0 / 0.0 | 0.3 / 0.1 | 0.0 / 0.0 |
| Stable built-up | 646.8 | 0.0 / 0.0 | 0.4 / 0.2 | 0.0 / 0.0 |
| Stable sand/fill | 19.9 | 0.5 / 0.2 | 15.2 / 5.9 | 0.7 / 0.2 |
| Wetland -> Built-up | 30.7 | 0.4 / 0.2 | 6.7 / 3.7 | 1.3 / 0.8 |
| Wetland -> Sand/fill | 5.4 | 1.2 / 0.5 | 20.2 / 10.1 | 4.0 / 1.8 |
| Vegetation -> Built-up | 159.9 | 0.1 / 0.0 | 1.6 / 0.7 | 0.2 / 0.1 |
| Vegetation -> Sand/fill | 123.8 | 0.2 / 0.1 | 4.4 / 1.5 | 0.4 / 0.1 |

**Reclaimed wetland (36.1 km²): 8.7 % ever flooded (Earth Engine 4.7 %). Vegetation converted to built-up/fill (283.7 km²): 2.8 % (Earth Engine 1.1 %). Ratio 3.1x (Earth Engine ~4x).**

## What this shows
- The main finding **holds on a second, independent platform**: land reclaimed from wetland floods about **3 times** as often as land converted from dry vegetation (Earth Engine: about 4 times).
- The ranking of classes is the same on both platforms: stable wetland > wetland -> sand/fill > wetland -> built-up > vegetation -> fill > vegetation -> built-up > stable dry land.
- Copernicus detects more flooding overall (roughly 1.5-2x in every class). Likely reasons: different backscatter processing (CDSE sigma0 ellipsoid vs Earth Engine's GRD processing), a 3x3 mean filter instead of a focal median, a dry reference built as the median of seasonal medians, and no JRC permanent-water mask. Absolute percentages therefore depend on processing choices; the **relative difference between classes is the robust result**.
