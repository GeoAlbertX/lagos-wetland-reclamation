# Urban heat on reclaimed land: run 1 (12 Dec 2026, provisional)

Script: `gee_lst_urban_heat.js` (first version: 30 m grid, cloud/shadow mask **and ST uncertainty ≤ 3 K**).
Landsat 8/9 C2 L2 scenes: 25 (dry season Nov 2013 – Mar 2014), 50 (Nov 2024 – Mar 2025).

## Stable land (same class 2014 and 2025)
| class | km² with valid LST | LST 2014 °C | LST 2025 °C | change |
|---|---|---|---|---|
| Water | 195.0 | 28.0 | 29.9 | +1.9 |
| Wetland/mangrove | 67.0 | 29.9 | 32.6 | +2.7 |
| Vegetation | 907.0 | 30.1 | 34.3 | +4.2 |
| Built-up | 451.1 | 38.6 | 42.6 | +3.9 |
| Sand/fill | 15.3 | 37.5 | 42.5 | +5.0 |

## Converted to built-up or sand/fill
| from → to | km² | LST 2014 | LST 2025 | change | extra vs stable same class | extra vs stable vegetation |
|---|---|---|---|---|---|---|
| Water → Built-up | 0.0 | 36.0 | 38.6 | 2.6 | 0.7 | -1.6 |
| Water → Sand/fill | 0.0 | 32.6 | 37.8 | 5.2 | 3.3 | 1.0 |
| Wetland → Built-up | 5.2 | 32.7 | 38.3 | 5.6 | 2.9 | 1.4 |
| Wetland → Sand/fill | 0.7 | 31.2 | 40.1 | 9.0 | 6.2 | 4.8 |
| Vegetation → Built-up | 97.8 | 33.7 | 39.9 | 6.2 | 2.0 | 2.0 |
| Vegetation → Sand/fill | 91.8 | 33.0 | 39.5 | 6.5 | 2.3 | 2.3 |

Summary: wetland → built/fill 32.5 → 38.5 °C (+6.0; +3.3 more than stable wetland); vegetation → built/fill +6.3 °C (+2.1 more than stable vegetation). Surface urban heat island (stable built-up − stable vegetation): 8.5 °C (2014), 8.2 °C (2025). Stable built-up − stable wetland, 2025: 10.0 °C.

## Problem: low coverage
Only ~1,830 km² of ~3,600 km² had valid LST in **both** years. Wetland → built/fill: 5.9 km² of the 38.9 km² mapped; stable wetland: 67 of ~224 km²; water → built/fill: ~0 of 12.2 km². The ST-uncertainty filter (≤ 3 K) and 2014 cloud probably removed humid, coastal and lagoon-edge pixels. That could bias the result, so these numbers are **not used on the CVs**. Run 2 drops the uncertainty filter and reports coverage per class.
