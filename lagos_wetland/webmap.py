"""Interactive Folium web map of the 2014 and 2025 maps and the change between them."""
import tempfile
from pathlib import Path

import folium
import numpy as np
from PIL import Image

from .classes import CLASS_COLOURS, CLASS_NAMES, URBAN

CHANGE_LAYERS = {
    "Wetland / mangrove → built-up or sand fill": (1, "#c51b8a"),
    "Water → built-up or sand fill": (0, "#ffd92f"),
    "Vegetation → built-up or sand fill": (2, "#f28e2b"),
}


def _hex_to_rgba(h, alpha=255):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (alpha,)


def _write_png(rgba, path, max_width=3000):
    img = Image.fromarray(rgba, "RGBA")
    if img.width > max_width:   # keep the web page light; nearest keeps class colours exact
        img = img.resize((max_width, round(img.height * max_width / img.width)), Image.NEAREST)
    img.save(path, optimize=True)


def landcover_rgba(landcover, mask, alpha=230):
    rgba = np.zeros(landcover.shape + (4,), np.uint8)
    for c, colour in CLASS_COLOURS.items():
        rgba[(landcover.data == c) & mask] = _hex_to_rgba(colour, alpha)
    return rgba


def change_rgba(before, after, mask, from_class, colour):
    rgba = np.zeros(before.shape + (4,), np.uint8)
    hit = mask & (before.data == from_class) & np.isin(after.data, URBAN)
    rgba[hit] = _hex_to_rgba(colour, 255)
    return rgba


def _legend_html(title, items):
    rows = "".join(
        f'<div><span style="display:inline-block;width:12px;height:12px;background:{c};'
        f'margin-right:6px;border:1px solid #555"></span>{n}</div>' for n, c in items)
    return (f'<div style="position:fixed;bottom:24px;left:12px;z-index:9999;background:white;'
            f'padding:8px 10px;border:1px solid #999;border-radius:6px;font:12px sans-serif;'
            f'max-width:260px"><b>{title}</b>{rows}</div>')


def build_webmap(before, after, boundary_geojson, mask, out_dir, stats_text="", title=None):
    """Write a self-contained index.html to `out_dir` (overlays embedded; ready for GitHub Pages).

    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp())
    b = before.bounds
    bounds = [[b.bottom, b.left], [b.top, b.right]]

    m = folium.Map(location=[(b.bottom + b.top) / 2, (b.left + b.right) / 2], zoom_start=10,
                   tiles=None, control_scale=True)
    folium.TileLayer("OpenStreetMap", name="Street map").add_to(m)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri, Maxar, Earthstar Geographics", name="Satellite (Esri)").add_to(m)

    for year, lc, show in (("2014", before, False), ("2025", after, True)):
        path = tmp / f"landcover_{year}.png"
        _write_png(landcover_rgba(lc, mask), path)
        folium.raster_layers.ImageOverlay(str(path.resolve()),
                                          bounds=bounds, name=f"Land cover {year}", show=show,
                                          interactive=False).add_to(m)

    for i, (name, (cls, colour)) in enumerate(CHANGE_LAYERS.items()):
        path = tmp / f"change_{i}.png"
        _write_png(change_rgba(before, after, mask, cls, colour), path)
        folium.raster_layers.ImageOverlay(str(path.resolve()),
                                          bounds=bounds, name=f"2014–2025: {name}", show=(cls == 1),
                                          interactive=False).add_to(m)

    folium.GeoJson(boundary_geojson, name="Lagos State boundary",
                   style_function=lambda _: {"color": "black", "weight": 1.5, "fill": False}).add_to(m)
    folium.LayerControl(collapsed=True, position="topright").add_to(m)

    items = [(CLASS_NAMES[c], CLASS_COLOURS[c]) for c in CLASS_NAMES] + \
            [(n, c) for n, (_, c) in CHANGE_LAYERS.items()]
    m.get_root().html.add_child(folium.Element(_legend_html("Legend", items)))
    head = title or "Lagos wetland loss, 2014–2025"
    m.get_root().html.add_child(folium.Element(
        f'<div style="position:fixed;top:10px;left:56px;z-index:9999;background:white;padding:8px 12px;'
        f'border:1px solid #999;border-radius:6px;font:13px sans-serif;max-width:min(420px, calc(100% - 130px))">'
        f'<b>{head}</b><br>{stats_text}</div>'))
    m.get_root().header.add_child(folium.Element(f"<title>{head}</title>"))
    out = out_dir / "index.html"
    m.save(str(out))
    return out
