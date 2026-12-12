"""Tests on small synthetic maps (no data download needed).

Run with:  python -m unittest discover -s tests -v
"""
import unittest

import numpy as np
from affine import Affine
from rasterio.coords import BoundingBox

from lagos_wetland.io import LandCover
from lagos_wetland.olofsson import stratified_area
from lagos_wetland.stats import change_matrix_km2, class_areas_km2, conversion_to_urban_km2, pixel_area_km2

RES = 0.00026949458523585647           # the 30 m grid of the study maps


def make(data, top=6.5):
    data = np.asarray(data, np.uint8)
    t = Affine(RES, 0, 3.0, 0, -RES, top)
    h, w = data.shape
    return LandCover(data, t, "EPSG:4326",
                     BoundingBox(3.0, top - h * RES, 3.0 + w * RES, top))


class TestPixelArea(unittest.TestCase):
    def test_close_to_900_m2_near_lagos(self):
        a = pixel_area_km2(make(np.zeros((2, 2))))
        self.assertAlmostEqual(a[0, 0] * 1e6, 900, delta=15)   # ~30 m x 30 m at 6.5°N

    def test_smaller_towards_poles(self):
        near_eq = pixel_area_km2(make(np.zeros((1, 1)), top=1.0))[0, 0]
        far = pixel_area_km2(make(np.zeros((1, 1)), top=60.0))[0, 0]
        self.assertLess(far, near_eq)


class TestAreas(unittest.TestCase):
    def setUp(self):
        self.before = make([[1, 1, 0], [2, 2, 3]])
        self.after = make([[1, 4, 3], [2, 3, 3]])
        self.px = pixel_area_km2(self.before)[0, 0]

    def test_class_areas_sum_to_total(self):
        s = class_areas_km2(self.before)
        self.assertAlmostEqual(s.sum(), pixel_area_km2(self.before).sum())
        self.assertAlmostEqual(s["Wetland / mangrove"], 2 * self.px, places=9)

    def test_mask_excludes_outside(self):
        mask = np.array([[True, True, False], [True, True, True]])
        self.assertAlmostEqual(class_areas_km2(self.before, mask)["Water"], 0.0)

    def test_change_matrix_conserves_area(self):
        m = change_matrix_km2(self.before, self.after)
        self.assertAlmostEqual(m.values.sum(), pixel_area_km2(self.before).sum())

    def test_conversion_to_urban(self):
        conv = conversion_to_urban_km2(self.before, self.after)
        self.assertAlmostEqual(conv["Wetland / mangrove"] / self.px, 1, places=3)   # one wetland -> fill
        self.assertAlmostEqual(conv["Water"] / self.px, 1, places=3)                # one water -> built
        self.assertAlmostEqual(conv["Other vegetation"] / self.px, 1, places=3)     # one veg -> built

    def test_grids_must_match(self):
        with self.assertRaises(ValueError):
            change_matrix_km2(self.before, make([[1, 1, 0, 0], [2, 2, 3, 3]]))


class TestOlofsson(unittest.TestCase):
    def test_perfect_map_returns_map_area(self):
        est, ci = stratified_area([1, 1, 2, 2], [1, 1, 0, 0], {1: 30.0, 2: 70.0})
        self.assertAlmostEqual(est, 30.0)
        self.assertAlmostEqual(ci, 0.0)

    def test_half_correct_stratum(self):
        est, ci = stratified_area([1, 1, 1, 1], [1, 0, 1, 0], {1: 40.0})
        self.assertAlmostEqual(est, 20.0)
        # Var = A^2 p(1-p)/(n-1) = 1600*0.25/3
        self.assertAlmostEqual(ci, 1.96 * np.sqrt(1600 * 0.25 / 3))

    def test_omission_in_other_stratum_adds_area(self):
        est, _ = stratified_area([1, 1, 2, 2, 2, 2], [1, 1, 1, 0, 0, 0], {1: 10.0, 2: 100.0})
        self.assertAlmostEqual(est, 10.0 + 25.0)


if __name__ == "__main__":
    unittest.main()


class TestStac(unittest.TestCase):
    def test_cog_and_catalogue(self):
        import json, tempfile
        from pathlib import Path
        from lagos_wetland.stac import NODATA, build_stac, is_cog
        import rasterio
        rng = np.random.default_rng(0)
        a = make(rng.integers(0, 5, (600, 700)))
        b = make(rng.integers(0, 5, (600, 700)))
        mask = np.ones(a.shape, bool); mask[:50] = False
        with tempfile.TemporaryDirectory() as d:
            maps = [dict(year=y, landcover=lc, mask=mask, start=f"{y-1}-11-01T00:00:00Z",
                         end=f"{y}-03-31T23:59:59Z", accuracy="90 %") for y, lc in ((2014, a), (2025, b))]
            cat = build_stac(maps, None, d)
            root = Path(d)
            self.assertEqual(json.loads(cat.read_text())["type"], "Catalog")
            coll = json.loads((root / "lagos-landcover" / "collection.json").read_text())
            self.assertEqual(len([l for l in coll["links"] if l["rel"] == "item"]), 2)
            # every relative link resolves to a file
            for js in root.rglob("*.json"):
                obj = json.loads(js.read_text())
                for l in obj["links"]:
                    if not l["href"].startswith("http"):
                        self.assertTrue((js.parent / l["href"]).resolve().exists(), (js, l["href"]))
                for asset in obj.get("assets", {}).values():
                    self.assertTrue((js.parent / asset["href"]).resolve().exists())
            tif = root / "lagos-landcover" / "lagos-landcover-2014" / "lagos-landcover-2014.tif"
            self.assertTrue(is_cog(tif))
            with rasterio.open(tif) as src:
                data = src.read(1)
                self.assertEqual(src.nodata, NODATA)
                self.assertTrue((data[:50] == NODATA).all())
                np.testing.assert_array_equal(data[50:], a.data[50:])
                self.assertIn(1, src.colormap(1))
