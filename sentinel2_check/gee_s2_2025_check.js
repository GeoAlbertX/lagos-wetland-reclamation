// =====================================================================
// Sentinel-2 (10 m) check of the 2025 Lagos land-cover map
// Author: Asikpo A. Albert
//
// Same classes, same training pins and same Random Forest settings as the
// Landsat 2025 map, but on Sentinel-2 (10 m) for the same dry season
// (Nov 2024 – Mar 2025). Then:
//   1. accuracy of the Sentinel-2 map on held-out pins (compare with Landsat 86.8%)
//   2. how often the Landsat and Sentinel-2 2025 maps agree (5,000 random points)
//   3. class areas, and wetland 2014 -> built-up/sand 2025 using the Sentinel-2 map
//
// HOW TO USE: this needs the training pins (water, wetland, vegetation,
// builtup, bare) that live as imports in your original classification script.
//   a. Open your original classification script (the one with the 5 imports).
//   b. Save -> "Save as..." -> name it lagos_s2_check.
//   c. In the copy, click inside the code, Ctrl+A, Ctrl+V (paste this script).
//      The imports stay; only the code is replaced. Save, then Run.
// =====================================================================

var ASSET_2014 = 'projects/shining-rampart-514608-s9/assets/lagos_landcover_2014';
var ASSET_2025 = 'projects/shining-rampart-514608-s9/assets/lagos_landcover_2025';
var TREES = 300;
var SEED = 42;
var AREA_SCALE = 20;   // area sums at 20 m keep the run inside the time limit

var lagos = ee.FeatureCollection('FAO/GAUL/2015/level1')
  .filter(ee.Filter.eq('ADM1_NAME', 'Lagos'));
var aoi = lagos.geometry();
Map.centerObject(aoi, 10);

// ---------------- Sentinel-2 with Cloud Score+ ---------------------------
var csPlus = ee.ImageCollection('GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED');
function s2(start, end) {
  return ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
    .filterBounds(aoi).filterDate(start, end)
    .linkCollection(csPlus, ['cs_cdf'])
    .map(function (img) {
      return img.updateMask(img.select('cs_cdf').gte(0.6))
        .select(['B2', 'B3', 'B4', 'B8', 'B11', 'B12'],
                ['blue', 'green', 'red', 'nir', 'swir1', 'swir2'])
        .divide(10000);
    });
}
var dry = s2('2024-11-01', '2025-04-01').median().clip(aoi);
var ndvi = dry.normalizedDifference(['nir', 'red']).rename('NDVI');
var ndviMax = s2('2024-04-01', '2025-04-01')
  .map(function (img) { return img.normalizedDifference(['nir', 'red']).rename('NDVI_max'); })
  .max().clip(aoi);
var elev = ee.ImageCollection('COPERNICUS/DEM/GLO30').select('DEM').mosaic()
  .clip(aoi).rename('elevation');
var composite = dry.addBands([
  ndvi,
  dry.normalizedDifference(['green', 'swir1']).rename('MNDWI'),
  dry.normalizedDifference(['swir1', 'nir']).rename('NDBI'),
  elev, ndviMax, ndviMax.subtract(ndvi).rename('NDVI_amp')
]);
var bands = ['blue', 'green', 'red', 'nir', 'swir1', 'swir2',
             'NDVI', 'MNDWI', 'NDBI', 'elevation', 'NDVI_max', 'NDVI_amp'];

// ---------------- train and classify --------------------------------------
var points = water.merge(wetland).merge(vegetation).merge(builtup).merge(bare);
var samples = composite.select(bands).sampleRegions({
  collection: points, properties: ['class'], scale: 10, tileScale: 4
}).randomColumn('rand', SEED);
var train = samples.filter(ee.Filter.lt('rand', 0.7));
var test = samples.filter(ee.Filter.gte('rand', 0.7));
var rf = ee.Classifier.smileRandomForest({numberOfTrees: TREES, seed: SEED})
  .train({features: train, classProperty: 'class', inputProperties: bands});
var s2map = composite.select(bands).classify(rf).rename('class');

// ---------------- 1. accuracy ---------------------------------------------
var names = ['water', 'wetland', 'vegetation', 'builtup', 'bare'];
var cm = test.classify(rf).errorMatrix('class', 'classification');
function pct(list) {
  return ee.List(list).map(function (x) { return ee.Number(x).multiply(100).round(); });
}
print(ee.String('S2 2025 | train ').cat(ee.Number(train.size()).format())
  .cat(' | test ').cat(ee.Number(test.size()).format())
  .cat(' | overall accuracy %: ').cat(ee.Number(cm.accuracy()).multiply(100).format('%.1f'))
  .cat(' | kappa: ').cat(ee.Number(cm.kappa()).format('%.2f')));
print(ee.String('S2 PRODUCERS % : ').cat(ee.String.encodeJSON(ee.Dictionary.fromLists(names,
  pct(ee.Array(cm.producersAccuracy()).project([0]).toList())))));
print(ee.String('S2 USERS % : ').cat(ee.String.encodeJSON(ee.Dictionary.fromLists(names,
  pct(ee.Array(cm.consumersAccuracy()).project([1]).toList())))));

// ---------------- 2. agreement with the Landsat 2025 map --------------------
var lc2014 = ee.Image(ASSET_2014).select(0).rename('l2014');
var l2025 = ee.Image(ASSET_2025).select(0).rename('landsat');
var pts = ee.FeatureCollection.randomPoints({region: aoi, points: 5000, seed: SEED});
var pair = l2025.addBands(s2map.rename('s2')).sampleRegions({
  collection: pts, scale: 10, tileScale: 4
});
var agree = pair.errorMatrix('landsat', 's2');
print(ee.String('AGREEMENT Landsat vs S2 2025 (5,000 random points): ')
  .cat(ee.Number(agree.accuracy()).multiply(100).format('%.1f')).cat('%'));
print(ee.String('AGREEMENT MATRIX (rows = Landsat, columns = S2; water, wetland, vegetation, builtup, bare): ')
  .cat(ee.String.encodeJSON(agree.array().toList())));

// ---------------- 3. areas ------------------------------------------------
var km2 = ee.Image.pixelArea().divide(1e6);
var areas = km2.addBands(s2map).reduceRegion({
  reducer: ee.Reducer.sum().group({groupField: 1, groupName: 'class'}),
  geometry: aoi, scale: AREA_SCALE, maxPixels: 1e13, tileScale: 16
});
print('S2 2025 area by class (km²; class 0 water ... 4 bare)', areas.get('groups'));

var fill = s2map.eq(3).or(s2map.eq(4));
var change = km2.updateMask(lc2014.eq(1).and(fill)).rename('wetland2014_to_fill_S2')
  .addBands(km2.updateMask(lc2014.eq(0).and(fill)).rename('water2014_to_fill_S2'))
  .reduceRegion({reducer: ee.Reducer.sum(), geometry: aoi, scale: AREA_SCALE,
    maxPixels: 1e13, tileScale: 16});
print('Change using S2 for 2025 (km²). Landsat assets gave wetland 38.9, water 12.1; preprint ~33',
  change);

// ---------------- map --------------------------------------------------------
var palette = ['1f78b4', '33a02c', 'b2df8a', 'e31a1c', 'fdbf6f'];
Map.addLayer(dry, {bands: ['red', 'green', 'blue'], min: 0, max: 0.25}, 'S2 true colour 2025');
Map.addLayer(l2025.clip(aoi), {min: 0, max: 4, palette: palette}, 'Landsat 2025 map (30 m)', false);
Map.addLayer(s2map, {min: 0, max: 4, palette: palette}, 'Sentinel-2 2025 map (10 m)');
Map.addLayer(lc2014.eq(1).and(fill).selfMask().clip(aoi), {palette: ['ff00ff']},
  'Wetland 2014 -> built/sand 2025 (S2)', false);

// If the area numbers time out, export the S2 map and re-run the areas on it:
Export.image.toAsset({
  image: s2map.toByte(), description: 'lagos_landcover_2025_s2',
  assetId: 'projects/shining-rampart-514608-s9/assets/lagos_landcover_2025_s2',
  region: aoi, scale: 10, maxPixels: 1e13
});
