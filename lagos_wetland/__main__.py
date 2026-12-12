"""Command line: python -m lagos_wetland <command> ...

  areas   <map.tif> <boundary.geojson>                      class areas (km²)
  change  <before.tif> <after.tif> <boundary.geojson>       change matrix and conversion to built-up/fill (km²)
  webmap  <before.tif> <after.tif> <boundary.geojson> <out_dir>   interactive Folium map (index.html)
  stac    <map2014.tif> <map2025.tif> <boundary.geojson> <out_dir>  Cloud-Optimized GeoTIFFs + STAC catalogue
"""
import sys

from . import boundary_mask, change_matrix_km2, class_areas_km2, conversion_to_urban_km2, load_boundary, read_landcover


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] not in {"areas", "change", "webmap", "stac"}:
        print(__doc__)
        return 1
    cmd, args = argv[0], argv[1:]
    if cmd == "areas":
        lc = read_landcover(args[0])
        mask = boundary_mask(load_boundary(args[1]), lc)
        print(class_areas_km2(lc, mask).round(1).to_string())
    elif cmd == "change":
        a, b = read_landcover(args[0]), read_landcover(args[1])
        mask = boundary_mask(load_boundary(args[2]), a)
        print("Change matrix (km², rows = before, columns = after)")
        print(change_matrix_km2(a, b, mask).round(1).to_string())
        print("\nBecame built-up or sand fill (km²)")
        print(conversion_to_urban_km2(a, b, mask).round(1).to_string())
    elif cmd == "stac":
        from .stac import build_stac
        a, b = read_landcover(args[0]), read_landcover(args[1])
        geom = load_boundary(args[2])
        mask = boundary_mask(geom, a)
        maps = [
            dict(year=2014, landcover=a, mask=mask, start="2013-11-01T00:00:00Z", end="2014-03-31T23:59:59Z", accuracy="95.5 %"),
            dict(year=2025, landcover=b, mask=mask, start="2024-11-01T00:00:00Z", end="2025-03-31T23:59:59Z", accuracy="86.8 % (kappa 0.83)"),
        ]
        print(f"Wrote {build_stac(maps, geom, args[3])}")
    else:
        from .webmap import build_webmap
        a, b = read_landcover(args[0]), read_landcover(args[1])
        geom = load_boundary(args[2])
        mask = boundary_mask(geom, a)
        conv = conversion_to_urban_km2(a, b, mask)
        text = (f"Became built-up or sand fill between 2014 and 2025 (pixel counts, provisional): "
                f"wetland/mangrove {conv['Wetland / mangrove']:.0f} km², "
                f"water {conv['Water']:.0f} km², vegetation {conv['Other vegetation']:.0f} km². "
                f"Landsat 8/9, 30 m, Random Forest. Validation in progress. "
                f'<a href="https://doi.org/10.31223/X5Z82M" target="_blank">Preprint</a> · '
                f'<a href="https://github.com/GeoAlbertX/lagos-wetland-reclamation" target="_blank">Code</a>')
        out = build_webmap(a, b, {"type": "Feature", "properties": {}, "geometry": geom}, mask, args[3], text)
        print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
