"""Class areas and change areas in km², using the true area of each pixel.

The maps are on a geographic (EPSG:4326) grid, so a pixel's area depends on
its latitude. Areas are computed row by row on a sphere rather than by
multiplying a pixel count by 900 m².
"""
import numpy as np
import pandas as pd

from .classes import CLASS_NAMES, URBAN

EARTH_RADIUS_M = 6_371_008.8


def pixel_area_km2(landcover):
    """Array of pixel areas (km²) with the same shape as the map."""
    t = landcover.transform
    rows = np.arange(landcover.shape[0] + 1)
    lat_edges = np.radians(t.f + rows * t.e)                    # top edge of each row
    dlon = np.radians(abs(t.a))
    row_area = EARTH_RADIUS_M ** 2 * dlon * np.abs(np.diff(np.sin(lat_edges))) / 1e6
    return np.repeat(row_area[:, None], landcover.shape[1], axis=1)


def class_areas_km2(landcover, mask=None):
    """Area of each class (km²) as a pandas Series indexed by class name."""
    area = pixel_area_km2(landcover)
    keep = np.ones(landcover.shape, bool) if mask is None else mask
    out = {CLASS_NAMES[c]: float(area[keep & (landcover.data == c)].sum()) for c in CLASS_NAMES}
    return pd.Series(out, name="area_km2")


def change_matrix_km2(before, after, mask=None):
    """From-to change matrix (km²): rows = class before, columns = class after."""
    if before.shape != after.shape or before.transform != after.transform:
        raise ValueError("The two maps must share the same grid.")
    area = pixel_area_km2(before)
    keep = np.ones(before.shape, bool) if mask is None else mask
    codes = list(CLASS_NAMES)
    m = np.zeros((len(codes), len(codes)))
    for i, a in enumerate(codes):
        sel_a = keep & (before.data == a)
        for j, b in enumerate(codes):
            m[i, j] = area[sel_a & (after.data == b)].sum()
    names = [CLASS_NAMES[c] for c in codes]
    return pd.DataFrame(m, index=pd.Index(names, name="before"), columns=pd.Index(names, name="after"))


def conversion_to_urban_km2(before, after, mask=None):
    """Area (km²) of each class that became built-up or sand fill."""
    m = change_matrix_km2(before, after, mask)
    urban_names = [CLASS_NAMES[c] for c in URBAN]
    not_urban_before = [n for c, n in CLASS_NAMES.items() if c not in URBAN]
    return m.loc[not_urban_before, urban_names].sum(axis=1).rename("to_built_or_fill_km2")
