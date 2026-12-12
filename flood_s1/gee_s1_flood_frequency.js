// =====================================================================
// Does reclaimed land flood? Sentinel-1 flood frequency, Lagos State
// Copernicus Sentinel-1 SAR (radar sees through rain clouds)
//
// Question: in the rainy seasons after reclamation (2020–2025), how
// often is open floodwater detected on land that became built-up or
// sand fill in 2014–2025, compared with land that did not change?
//
// Method
//  - Sentinel-1 GRD, IW mode, VV, one orbit direction (same viewing
//    geometry throughout); 3x3 focal median speckle filter.
//  - Reference = dry-season (Dec–Feb) median backscatter of the same
//    years. A pixel is "flooded" in a rainy-season scene (Jun–Oct) when
//    VV < -18 dB AND it is at least 3 dB darker than its dry reference.
//  - Permanent water (JRC Global Surface Water occurrence > 50 %) and
//    land that was water in 2014 or 2025 are excluded from "flooded".
//  - Flood frequency = flooded scenes / valid scenes, per pixel.
//    Summarised by land-cover transition (2014 -> 2025 Random Forest maps).
//
// Caveats: SAR misses shallow water under buildings and trees (double
// bounce, canopy), so flooding in dense built-up areas is UNDER-counted;
// results are a lower bound and best compared between classes, not as
// absolute flood areas. Land-cover maps are provisional until the
// stratified validation is finished.
// =====================================================================

var ASSET_2014 = 'projects/shining-rampart-514608-s9/assets/lagos_landcover_2014';
var ASSET_2025 = 'projects/shining-rampart-514608-s9/assets/lagos_landcover_2025';
var NAMES = ['Water', 'Wetland/mangrove', 'Vegetation', 'Built-up', 'Sand/fill'];
var YEARS = [2020, 2021, 2022, 2023, 2024, 2025];
var ORBIT = 'DESCENDING';   // change to 'ASCENDING' if the scene count below is 0

var lagos = ee.FeatureCollection('FAO/GAUL/2015/level1')
  .filter(ee.Filter.eq('ADM1_NAME', 'Lagos'));
var aoi = lagos.geometry();
Map.centerObject(aoi, 10);

var lc14 = ee.Image(ASSET_2014).select(0);
var lc25 = ee.Image(ASSET_2025).select(0);

var s1 = ee.ImageCollection('COPERNICUS/S1_GRD')
  .filterBounds(aoi)
  .filter(ee.Filter.eq('instrumentMode', 'IW'))
  .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV'))
  .filter(ee.Filter.eq('orbitProperties_pass', ORBIT))
  .select('VV')
  .map(function (img) {
    return img.focalMedian(1.5, 'square', 'pixels').copyProperties(img, ['system:time_start']);
  });

function season(year, m1, m2) {   // months m1..m2 of `year`
  return s1.filterDate(ee.Date.fromYMD(year, m1, 1), ee.Date.fromYMD(year, m2, 1).advance(1, 'month'));
}

var dryList = [], wetList = [];
YEARS.forEach(function (y) {
  dryList.push(s1.filterDate(ee.Date.fromYMD(y - 1, 12, 1), ee.Date.fromYMD(y, 3, 1)));
  wetList.push(season(y, 6, 10));
});
var dry = dryList.reduce(function (a, b) { return a.merge(b); });
var wet = wetList.reduce(function (a, b) { return a.merge(b); });
print('Sentinel-1 scenes (' + ORBIT + '): dry-season reference', dry.size(), 'rainy-season', wet.size());
YEARS.forEach(function (y) { print('  rainy season ' + y + ':', season(y, 6, 10).size()); });

var ref = dry.median().rename('ref');

var jrc = ee.Image('JRC/GSW1_4/GlobalSurfaceWater').select('occurrence').unmask(0);
var notWater = jrc.lte(50).and(lc14.neq(0)).and(lc25.neq(0));

var flooded = wet.map(function (img) {
  var f = img.lt(-18).and(img.lt(ref.subtract(3))).and(notWater);
  return f.rename('flood').updateMask(img.mask());
});
var nFlood = flooded.sum().rename('nflood');
var nValid = flooded.count().rename('nvalid');
var freq = nFlood.divide(nValid).multiply(100).rename('freq').clip(aoi);

Map.addLayer(ref.clip(aoi), {min: -25, max: 0}, 'Dry-season reference VV (dB)', false);
Map.addLayer(freq.updateMask(freq.gt(0)), {min: 0, max: 30, palette: ['c6dbef', '6baed6', '2171b5', '08306b']},
             'Flood frequency, rainy seasons 2020–2025 (% of scenes)');
Map.addLayer(lc14.multiply(10).add(lc25).eq(13).or(lc14.multiply(10).add(lc25).eq(14)).selfMask(),
             {palette: ['ff00ff']}, 'Wetland -> built-up or fill (2014–2025)', false);

// ---------------- Statistics by transition --------------------------
var code = lc14.multiply(10).add(lc25).rename('code');
var everFlooded = nFlood.gte(1).rename('ever');      // flooded in at least one scene
var often = freq.gte(10).rename('often');            // flooded in >= 10 % of scenes
var stack = freq.addBands(everFlooded).addBands(often)
  .addBands(ee.Image(1).rename('n')).addBands(code)
  .updateMask(nValid.gt(0));

var stats = stack.reduceRegion({
  reducer: ee.Reducer.mean().repeat(3)
    .combine({reducer2: ee.Reducer.count(), sharedInputs: false})
    .group({groupField: 4, groupName: 'code'}),
  geometry: aoi, scale: 30, maxPixels: 1e11, tileScale: 16
});
print('Computing flood statistics by land-cover change... (can take 5-15 minutes)');

function f1(x) { return (Math.round(x * 10) / 10).toFixed(1); }

ee.List(stats.get('groups')).evaluate(function (groups, err) {
  if (err) { print('ERROR: ' + err); return; }
  var by = {};
  groups.forEach(function (g) { by[g.code] = g; });
  function line(label, g) {
    if (!g) return;
    print(label + ' | ' + f1(g.count * 900 / 1e6) + ' km2 | mean frequency ' + f1(g.mean[0]) +
          ' % | ever flooded ' + f1(100 * g.mean[1]) + ' % | flooded in >=10 % of scenes ' + f1(100 * g.mean[2]) + ' %');
  }
  print('--- STABLE LAND ---');
  [1, 2, 3, 4].forEach(function (k) { line(NAMES[k] + ' (stable)', by[k * 11]); });
  print('--- CONVERTED TO BUILT-UP OR SAND/FILL (2014 -> 2025) ---');
  [1, 2].forEach(function (from) {
    [3, 4].forEach(function (to) { line(NAMES[from] + ' -> ' + NAMES[to], by[from * 10 + to]); });
  });
  // pooled wetland -> built/fill vs stable built-up
  function pool(codes) {
    var n = 0, a = 0, b = 0, c = 0;
    codes.forEach(function (k) { var g = by[k]; if (!g) return;
      n += g.count; a += g.mean[0] * g.count; b += g.mean[1] * g.count; c += g.mean[2] * g.count; });
    return {n: n, freq: a / n, ever: 100 * b / n, often: 100 * c / n};
  }
  var w = pool([13, 14]), v = pool([23, 24]), sb = pool([33]);
  print('--- SUMMARY ---');
  print('Reclaimed wetland (wetland -> built-up/fill, ' + f1(w.n * 900 / 1e6) + ' km2): ever flooded ' + f1(w.ever) +
        ' %, often flooded ' + f1(w.often) + ' %, mean frequency ' + f1(w.freq) + ' %');
  print('Vegetation -> built-up/fill (' + f1(v.n * 900 / 1e6) + ' km2): ever flooded ' + f1(v.ever) + ' %, often ' + f1(v.often) + ' %');
  print('Stable built-up (' + f1(sb.n * 900 / 1e6) + ' km2): ever flooded ' + f1(sb.ever) + ' %, often ' + f1(sb.often) + ' %');
  print('Ratio, reclaimed wetland vs stable built-up (ever flooded): ' + f1(w.ever / sb.ever) + 'x');
});
