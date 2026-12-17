// =====================================================================
// AI demo, step 1: export Sentinel-2 image patches around the training pins
// Author: Asikpo A. Albert
//
// For each training pin (water, wetland, vegetation, builtup, bare) this saves
// a 15 x 15 pixel patch (150 m x 150 m at 10 m) of the Sentinel-2 dry-season
// composite (Nov 2024 - Mar 2025, Cloud Score+ >= 0.6): 6 bands + NDVI, MNDWI, NDBI.
// The CSV goes to Google Drive (folder "lagos_ai_demo"). A small convolutional
// neural network is then trained on it in Colab (ai_demo/cnn_vs_rf.ipynb).
//
// HOW TO USE (same as the Sentinel-2 check): this needs the training pins that
// live as imports in your original classification script.
//   a. Open your original classification script (the one with the 5 imports).
//   b. Save -> "Save as..." -> name it lagos_ai_patches.
//   c. In the copy, click inside the code, Ctrl+A, Ctrl+V (paste this script).
//      The imports stay; only the code is replaced. Save, then Run.
//   d. Open the Tasks tab (top right), click RUN next to "lagos_s2_patches", then RUN again.
//   e. When it finishes (a few minutes), download lagos_s2_patches.csv from your
//      Google Drive folder "lagos_ai_demo".
// =====================================================================

var RADIUS = 7;   // 7 -> 15 x 15 pixels
var lagos = ee.FeatureCollection('FAO/GAUL/2015/level1')
  .filter(ee.Filter.eq('ADM1_NAME', 'Lagos'));
var aoi = lagos.geometry();

var csPlus = ee.ImageCollection('GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED');
var dry = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterBounds(aoi).filterDate('2024-11-01', '2025-04-01')
  .linkCollection(csPlus, ['cs_cdf'])
  .map(function (img) {
    return img.updateMask(img.select('cs_cdf').gte(0.6))
      .select(['B2', 'B3', 'B4', 'B8', 'B11', 'B12'],
              ['blue', 'green', 'red', 'nir', 'swir1', 'swir2'])
      .divide(10000);
  }).median();

var img = dry.addBands([
  dry.normalizedDifference(['nir', 'red']).rename('NDVI'),
  dry.normalizedDifference(['green', 'swir1']).rename('MNDWI'),
  dry.normalizedDifference(['swir1', 'nir']).rename('NDBI')
]).unmask(0).float();

var bands = ['blue', 'green', 'red', 'nir', 'swir1', 'swir2', 'NDVI', 'MNDWI', 'NDBI'];
var patches = img.select(bands)
  .neighborhoodToArray(ee.Kernel.square(RADIUS, 'pixels'));

var points = water.merge(wetland).merge(vegetation).merge(builtup).merge(bare);
var samples = patches.sampleRegions({
  collection: points, properties: ['class'], scale: 10, tileScale: 8, geometries: true
}).map(function (f) {
  var c = f.geometry().coordinates();
  return f.set({lon: c.get(0), lat: c.get(1)});
});

print('Pins per class', points.aggregate_histogram('class'));
print('Example patch (first pin)', samples.first());
Map.centerObject(aoi, 10);
Map.addLayer(dry, {bands: ['red', 'green', 'blue'], min: 0, max: 0.25}, 'Sentinel-2 dry 2024/25');
Map.addLayer(points, {color: 'yellow'}, 'Training pins');

Export.table.toDrive({
  collection: samples,
  description: 'lagos_s2_patches',
  folder: 'lagos_ai_demo',
  fileFormat: 'CSV',
  selectors: ['class', 'lon', 'lat'].concat(bands)
});
