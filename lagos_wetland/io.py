"""Reading the land-cover rasters and the Lagos State boundary."""
import json
from dataclasses import dataclass

import numpy as np
import rasterio
from rasterio.features import geometry_mask


@dataclass
class LandCover:
    """A classified land-cover map: class codes plus the grid they sit on."""
    data: np.ndarray          # 2-D array of class codes (uint8)
    transform: object         # affine transform (pixel -> lon/lat)
    crs: object
    bounds: object            # rasterio BoundingBox (left, bottom, right, top)

    @property
    def shape(self):
        return self.data.shape


def read_landcover(path):
    """Read a single-band land-cover GeoTIFF exported from Earth Engine."""
    with rasterio.open(path) as src:
        return LandCover(src.read(1), src.transform, src.crs, src.bounds)


def load_boundary(geojson_path, name="Lagos", name_field="shapeName"):
    """Return the GeoJSON geometry of one admin unit (default: Lagos State in geoBoundaries ADM1)."""
    with open(geojson_path, encoding="utf-8") as f:
        features = json.load(f)["features"]
    for ft in features:
        if ft["properties"].get(name_field) == name:
            return ft["geometry"]
    raise ValueError(f"No feature with {name_field} == {name!r} in {geojson_path}")


def boundary_mask(geometry, landcover):
    """Boolean array, True for pixels inside `geometry`.

    The exported maps store pixels outside Lagos as 0 (the code for water),
    so every statistic must be restricted to this mask.
    """
    return geometry_mask([geometry], out_shape=landcover.shape,
                         transform=landcover.transform, invert=True)
