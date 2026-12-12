"""lagos_wetland: tools for the Lagos wetland-loss study (Asikpo A. Albert).

Reads the exported 30 m land-cover GeoTIFFs (2014 and 2025), computes class
areas and from-to change areas on the true pixel area, estimates areas with
confidence intervals from a stratified validation sample (Olofsson et al. 2014),
builds an interactive Folium web map, and publishes the maps as
Cloud-Optimized GeoTIFFs with a STAC catalogue.
"""
from .classes import CLASS_COLOURS, CLASS_NAMES
from .io import boundary_mask, load_boundary, read_landcover
from .stats import change_matrix_km2, class_areas_km2, conversion_to_urban_km2, pixel_area_km2

__version__ = "0.2.0"
__all__ = [
    "CLASS_NAMES", "CLASS_COLOURS", "read_landcover", "load_boundary", "boundary_mask",
    "pixel_area_km2", "class_areas_km2", "change_matrix_km2", "conversion_to_urban_km2",
]
