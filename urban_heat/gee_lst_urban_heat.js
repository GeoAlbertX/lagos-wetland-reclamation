// =====================================================================
// Urban heat on reclaimed land, Lagos State, 2014 vs 2025
// Landsat 8/9 Collection 2 Level-2 surface temperature (ST_B10)
//
// Question: does land converted from wetland, water or vegetation to
// built-up land or sand fill (2014 -> 2025) get hotter at the surface,
// compared with land that did not change?
//
// Method
//  - Dry-season median land surface temperature (LST) for Nov–Mar,
//    the same season as the land-cover maps (2014 = Nov 2013 – Mar 2014,
//    2025 = Nov 2024 – Mar 2025). Clouds and shadows are masked
//    (run 1 also masked ST uncertainty > 3 K, which removed half of Lagos).
//  - LST is grouped by land-cover transition (2014 class -> 2025 class)
//    from the project's Random Forest maps.
//  - Because the two dry seasons differ in weather, the warming of
//    converted land is compared with the warming of land that stayed
//    the same (difference-in-differences), and the surface urban heat
//    island (SUHI) is reported as stable built-up minus stable vegetation.
//
// Caveats: Landsat thermal data are collected at 100 m (delivered at
// 30 m); LST is skin temperature at ~10:30 local time, not air
// temperature; single-season composites; land-cover maps are
// provisional until the stratified validation is finished.
// =====================================================================

var ASSET_2014 = 'projects/shining-rampart-514608-s9/assets/lagos_landcover_2014';
var ASSET_2025 = 'projects/shining-rampart-514608-s9/assets/lagos_landcover_2025';
var NAMES = ['Water', 'Wetland/mangrove', 'Vegetation', 'Built-up', 'Sand/fill'];

var lagos = ee.FeatureCollection('FAO/GAUL/2015/level1')
  .filter(ee.Filter.eq('ADM1_NAME', 'Lagos'));
var aoi = lagos.geometry();
Map.centerObject(aoi, 10);

var lc14 = ee.Image(ASSET_2014).select(0).rename('lc14');
var lc25 = ee.Image(ASSET_2025).select(0).rename('lc25');

// ---------------- Land surface temperature (deg C) -------------------
function lstImage(img) {
  var qa = img.select('QA_PIXEL');
  var clear = qa.bitwiseAnd(1 << 1).eq(0)        // dilated cloud
    .and(qa.bitwiseAnd(1 << 3).eq(0))            // cloud
    .and(qa.bitwiseAnd(1 << 4).eq(0));           // cloud shadow
  var lst = img.select('ST_B10').multiply(0.00341802).add(149.0).subtract(273.15);
  return lst.rename('lst').updateMask(clear)
            .copyProperties(img, ['system:time_start']);
}

function dryLST(year) {
  var start = ee.Date.fromYMD(year - 1, 11, 1);
  var end = ee.Date.fromYMD(year, 4, 1);
  var col = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')
    .merge(ee.ImageCollection('LANDSAT/LC09/C02/T1_L2'))
    .filterBounds(aoi).filterDate(start, end)
    .filter(ee.Filter.lt('CLOUD_COVER', 60));
  print('Landsat scenes used, dry season ending ' + year + ':', col.size());
  return col.map(lstImage).median().clip(aoi);
}

var lst14 = dryLST(2014).rename('lst14');
var lst25 = dryLST(2025).rename('lst25');
var dlst = lst25.subtract(lst14).rename('dlst');

var vis = {min: 24, max: 40, palette: ['313695', '74add1', 'ffffbf', 'f46d43', 'a50026']};
Map.addLayer(lst14, vis, 'LST 2014 dry season (deg C)', false);
Map.addLayer(lst25, vis, 'LST 2025 dry season (deg C)');
Map.addLayer(dlst, {min: -4, max: 4, palette: ['2166ac', 'f7f7f7', 'b2182b']}, 'LST change 2014-2025 (deg C)', false);

// ---------------- Statistics by transition --------------------------
var code = lc14.multiply(10).add(lc25).rename('code');
var both = lst14.mask().and(lst25.mask());
var stack = lst14.addBands(lst25).addBands(dlst)
  .addBands(ee.Image(1).rename('n')).addBands(code)
  .updateMask(both);

var reducer = ee.Reducer.mean().repeat(3)
  .combine({reducer2: ee.Reducer.count(), sharedInputs: false})
  .group({groupField: 4, groupName: 'code'});

var stats = stack.reduceRegion({
  reducer: reducer, geometry: aoi, scale: 30,
  maxPixels: 1e11, tileScale: 16
});
var allPx = ee.Image(1).rename('n').addBands(code).reduceRegion({
  reducer: ee.Reducer.count().group({groupField: 1, groupName: 'code'}),
  geometry: aoi, scale: 30, maxPixels: 1e11, tileScale: 16
});
print('Computing temperature by land-cover change... (can take 5-15 minutes; results appear below)');

function f1(x) { return (Math.round(x * 10) / 10).toFixed(1); }

ee.Dictionary({lst: stats.get('groups'), all: allPx.get('groups')}).evaluate(function (res, err) {
  if (err) { print('ERROR: ' + err); return; }
  var groups = res.lst;
  var byCode = {}, total = {};
  groups.forEach(function (g) { byCode[g.code] = g; });
  res.all.forEach(function (g) { total[g.code] = g.count; });
  function cov(c) { var g = byCode[c]; return total[c] ? Math.round(100 * (g ? g.count : 0) / total[c]) + '%' : 'n/a'; }
  function row(c) { return byCode[c]; }
  function km2(g) { return g ? f1(g.count * 900 / 1e6) : '0'; }

  // 1) Stable classes
  print('--- STABLE LAND (same class in 2014 and 2025) ---');
  print('class | km2 with LST | coverage | LST 2014 | LST 2025 | change (deg C)');
  for (var k = 0; k < 5; k++) {
    var g = row(k * 10 + k);
    if (g) print(NAMES[k] + ' | ' + km2(g) + ' | ' + cov(k * 11) + ' | ' + f1(g.mean[0]) + ' | ' + f1(g.mean[1]) + ' | ' + f1(g.mean[2]));
  }

  // 2) Converted land
  print('--- CONVERTED TO BUILT-UP OR SAND/FILL ---');
  print('from -> to | km2 with LST | coverage | LST 2014 | LST 2025 | change | extra warming vs stable same class | vs stable vegetation');
  var vegStable = row(22);
  [0, 1, 2].forEach(function (from) {
    [3, 4].forEach(function (to) {
      var g = row(from * 10 + to);
      var stable = row(from * 10 + from);
      if (!g) return;
      print(NAMES[from] + ' -> ' + NAMES[to] + ' | ' + km2(g) + ' | ' + cov(from * 10 + to) + ' | ' + f1(g.mean[0]) + ' | ' + f1(g.mean[1]) +
            ' | ' + f1(g.mean[2]) + ' | ' + (stable ? f1(g.mean[2] - stable.mean[2]) : 'n/a') +
            ' | ' + f1(g.mean[2] - vegStable.mean[2]));
    });
  });

  // 3) Combined: all wetland -> built-up or fill (area-weighted)
  function pooled(codes) {
    var n = 0, s14 = 0, s25 = 0;
    codes.forEach(function (c) {
      var g = row(c); if (!g) return;
      n += g.count; s14 += g.mean[0] * g.count; s25 += g.mean[1] * g.count;
    });
    return {n: n, a: s14 / n, b: s25 / n};
  }
  var wet = pooled([13, 14]), veg = pooled([23, 24]);
  var ws = row(11);
  print('--- SUMMARY ---');
  print('Wetland/mangrove -> built-up or fill: ' + f1(wet.n * 900 / 1e6) + ' km2, ' + f1(wet.a) + ' -> ' + f1(wet.b) +
        ' deg C (change ' + f1(wet.b - wet.a) + '); stable wetland changed ' + f1(ws.mean[2]) +
        ' -> extra warming from conversion about ' + f1((wet.b - wet.a) - ws.mean[2]) + ' deg C');
  print('Vegetation -> built-up or fill: ' + f1(veg.n * 900 / 1e6) + ' km2, change ' + f1(veg.b - veg.a) +
        ' deg C; extra warming vs stable vegetation about ' + f1((veg.b - veg.a) - vegStable.mean[2]) + ' deg C');
  var bs = row(33);
  print('Surface urban heat island (stable built-up minus stable vegetation): 2014 ' +
        f1(bs.mean[0] - vegStable.mean[0]) + ' deg C, 2025 ' + f1(bs.mean[1] - vegStable.mean[1]) + ' deg C');
  print('Stable built-up minus stable wetland/mangrove, 2025: ' + f1(bs.mean[1] - ws.mean[1]) + ' deg C');
});
