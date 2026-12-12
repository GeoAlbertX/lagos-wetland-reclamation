"""Cloud-Optimized GeoTIFFs (COG) and a static STAC catalogue for the land-cover maps.

STAC (SpatioTemporal Asset Catalog, https://stacspec.org) is the open standard used by
NASA, ESA/Copernicus and Microsoft Planetary Computer to describe geospatial data.
The catalogue written here is "self-contained": every link is relative, so it works
from a local folder, from GitHub Pages, or from any web server.
"""
import json
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling

from .classes import CLASS_COLOURS, CLASS_NAMES
from .stats import class_areas_km2

STAC_VERSION = "1.0.0"
EXT = [
    "https://stac-extensions.github.io/projection/v2.0.0/schema.json",
    "https://stac-extensions.github.io/raster/v1.1.0/schema.json",
    "https://stac-extensions.github.io/classification/v2.0.0/schema.json",
]
NODATA = 255                     # outside Lagos State (class 0 is water, so 0 cannot be nodata)
LICENSE = "MIT"
PROVIDERS = [{"name": "Asikpo A. Albert", "roles": ["producer", "processor", "licensor"],
              "url": "https://github.com/GeoAlbertX/lagos-wetland-reclamation"}]
LINKS_EXTRA = [
    {"rel": "cite-as", "href": "https://doi.org/10.5281/zenodo.24658032", "title": "Zenodo archive (latest version)"},
    {"rel": "related", "href": "https://doi.org/10.31223/X5Z82M", "title": "EarthArXiv preprint"},
    {"rel": "license", "href": "https://opensource.org/license/mit", "title": "MIT licence"},
]


def _hex_to_rgba(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def write_cog(landcover, mask, path):
    """Write a land-cover map as a Cloud-Optimized GeoTIFF.

    Pixels outside `mask` become NODATA (255); a colour table and overviews
    (mode resampling, so classes are never blended) are embedded.
    """
    data = np.where(mask, landcover.data, NODATA).astype(np.uint8)
    profile = {
        "driver": "COG", "dtype": "uint8", "count": 1, "nodata": NODATA,
        "width": data.shape[1], "height": data.shape[0],
        "crs": landcover.crs, "transform": landcover.transform,
        "compress": "DEFLATE", "blocksize": 512,
        "overview_resampling": "MODE", "resampling": "MODE",
    }
    # Write a temporary tiled GTiff with the colour table, then convert to COG (keeps the colormap).
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp.tif")
    with rasterio.open(tmp, "w", driver="GTiff", dtype="uint8", count=1, nodata=NODATA,
                       width=data.shape[1], height=data.shape[0], crs=landcover.crs,
                       transform=landcover.transform, tiled=True) as dst:
        dst.write(data, 1)
        dst.write_colormap(1, {k: _hex_to_rgba(c) for k, c in CLASS_COLOURS.items()})
        dst.update_tags(1, CLASSES=";".join(f"{k}={v}" for k, v in CLASS_NAMES.items()))
    with rasterio.open(tmp) as src:
        with rasterio.open(path, "w", **profile) as dst:
            dst.write(src.read(1), 1)
            dst.write_colormap(1, src.colormap(1))
            dst.update_tags(1, **src.tags(1))
    tmp.unlink()
    return path


def write_thumbnail(landcover, mask, path, width=800):
    """Small colour PNG preview (transparent outside Lagos)."""
    from PIL import Image
    rgba = np.zeros(landcover.shape + (4,), np.uint8)
    for k, c in CLASS_COLOURS.items():
        rgba[(landcover.data == k) & mask] = _hex_to_rgba(c)
    img = Image.fromarray(rgba, "RGBA")
    h = max(1, round(img.height * width / img.width))
    img.resize((width, h), Image.NEAREST).save(path, optimize=True)
    return Path(path)


def is_cog(path):
    """True if the file is tiled, has internal overviews and the COG layout flag."""
    with rasterio.open(path) as src:
        layout = src.tags(ns="IMAGE_STRUCTURE").get("LAYOUT", "")
        return src.profile.get("tiled", False) and len(src.overviews(1)) > 0 and layout == "COG"


def _bbox_geom(bounds):
    l, b, r, t = bounds.left, bounds.bottom, bounds.right, bounds.top
    return [l, b, r, t], {"type": "Polygon", "coordinates": [[[l, b], [r, b], [r, t], [l, t], [l, b]]]}


def _classes():
    return [{"value": k, "name": v.lower().replace(" / ", "_").replace(" ", "_"), "description": v,
             "color_hint": CLASS_COLOURS[k].lstrip("#").upper()} for k, v in CLASS_NAMES.items()]


def build_stac(maps, boundary_geometry, out_dir, base_title="Lagos State land cover"):
    """Write COGs plus catalog.json / collection.json / item JSONs under `out_dir`.

    maps: list of dicts with keys year, landcover, mask, start, end, accuracy.
    Returns the path of catalog.json.
    """
    out = Path(out_dir)
    coll_dir = out / "lagos-landcover"
    items, all_bounds, years = [], [], []
    for m in maps:
        year, lc = m["year"], m["landcover"]
        item_id = f"lagos-landcover-{year}"
        idir = coll_dir / item_id
        cog = write_cog(lc, m["mask"], idir / f"{item_id}.tif")
        bbox, geom = _bbox_geom(lc.bounds)
        all_bounds.append(bbox); years.append(m)
        areas = class_areas_km2(lc, m["mask"]).round(1)
        assets = {
            "data": {
                "href": f"./{cog.name}", "type": "image/tiff; application=geotiff; profile=cloud-optimized",
                "title": f"Land cover {year} (Cloud-Optimized GeoTIFF)", "roles": ["data"],
                "classification:classes": _classes(),
                "raster:bands": [{"data_type": "uint8", "nodata": NODATA, "spatial_resolution": 30,
                                  "sampling": "area"}],
                "proj:code": "EPSG:4326", "proj:shape": list(lc.shape),
                "proj:transform": list(lc.transform)[:6],
            }
        }
        thumb = write_thumbnail(lc, m["mask"], idir / f"{item_id}-thumbnail.png")
        assets["thumbnail"] = {"href": f"./{thumb.name}", "type": "image/png",
                               "title": f"Land cover {year} (preview)", "roles": ["thumbnail"]}
        item = {
            "type": "Feature", "stac_version": STAC_VERSION, "stac_extensions": EXT, "id": item_id,
            "geometry": boundary_geometry or geom, "bbox": bbox,
            "properties": {
                "title": f"{base_title} {year}",
                "description": (f"Random Forest classification of the Landsat 8/9 dry-season composite "
                                f"({m['start'][:7]} to {m['end'][:7]}) in Google Earth Engine; "
                                f"overall accuracy {m['accuracy']}. Provisional until the stratified validation is finished."),
                "datetime": None, "start_datetime": m["start"], "end_datetime": m["end"],
                "platform": "landsat-8, landsat-9", "instruments": ["oli"], "gsd": 30,
                "license": LICENSE, "providers": PROVIDERS,
                "lagos:class_areas_km2": {str(k): float(v) for k, v in areas.items()},
            },
            "assets": assets,
            "links": [
                {"rel": "root", "href": "../../catalog.json", "type": "application/json"},
                {"rel": "parent", "href": "../collection.json", "type": "application/json"},
                {"rel": "collection", "href": "../collection.json", "type": "application/json"},
            ] + LINKS_EXTRA,
            "collection": "lagos-landcover",
        }
        _dump(item, idir / f"{item_id}.json")
        items.append(item_id)

    l = min(b[0] for b in all_bounds); bo = min(b[1] for b in all_bounds)
    r = max(b[2] for b in all_bounds); t = max(b[3] for b in all_bounds)
    collection = {
        "type": "Collection", "stac_version": STAC_VERSION, "stac_extensions": [EXT[2]],
        "id": "lagos-landcover", "title": base_title + ", 2014 and 2025",
        "description": ("30 m land-cover maps of Lagos State, Nigeria (water, wetland/mangrove, other vegetation, "
                        "built-up, bare sand/fill) from Landsat 8/9 and Random Forest in Google Earth Engine, "
                        "used to measure wetland loss to land reclamation. Pixels outside Lagos State are nodata (255)."),
        "keywords": ["land cover", "wetlands", "mangroves", "land reclamation", "Lagos", "Nigeria", "Landsat"],
        "license": LICENSE, "providers": PROVIDERS,
        "extent": {"spatial": {"bbox": [[l, bo, r, t]]},
                   "temporal": {"interval": [[min(m["start"] for m in years), max(m["end"] for m in years)]]}},
        "summaries": {"gsd": [30], "platform": ["landsat-8", "landsat-9"], "classification:classes": _classes()},
        "links": [
            {"rel": "root", "href": "../catalog.json", "type": "application/json"},
            {"rel": "parent", "href": "../catalog.json", "type": "application/json"},
        ] + [{"rel": "item", "href": f"./{i}/{i}.json", "type": "application/geo+json"} for i in items] + LINKS_EXTRA,
    }
    _dump(collection, coll_dir / "collection.json")
    catalog = {
        "type": "Catalog", "stac_version": STAC_VERSION, "id": "lagos-wetland-reclamation",
        "title": "Lagos wetland reclamation: open geospatial data",
        "description": "STAC catalogue for the Lagos wetland-loss study by Asikpo A. Albert. Data are Cloud-Optimized GeoTIFFs.",
        "links": [
            {"rel": "root", "href": "./catalog.json", "type": "application/json"},
            {"rel": "child", "href": "./lagos-landcover/collection.json", "type": "application/json"},
        ] + LINKS_EXTRA,
    }
    _dump(catalog, out / "catalog.json")
    return out / "catalog.json"


def _dump(obj, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
