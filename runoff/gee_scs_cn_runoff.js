// =====================================================================
// What does filling Lagos' wetlands do to storm runoff?
// SCS Curve Number (SCS-CN) screening estimate on the 2014 and 2025
// land-cover maps, plus a "fill the remaining wetlands" scenario.
// Author: Asikpo A. Albert
//
// HOW TO USE: paste into the Code Editor and click Run. Results print in
// the Console; the map shows extra runoff for a 100 mm storm.
//
// METHOD (USDA SCS-CN, TR-55, normal antecedent moisture):
//   S = 25400 / CN - 254 (mm);  Q = (P - 0.2 S)^2 / (P + 0.8 S) when P > 0.2 S
// Curve numbers by land-cover class and hydrologic soil group (A, B, C, D):
//   Wetland/mangrove: two assumptions, because wetlands store water rather than
//     soak it in, and are often saturated in the rainy season:
//       "unsaturated": woods, good condition      30 55 70 77
//       "saturated":   wet, poorly drained ground 85 85 85 85
//   Other vegetation: pasture/grassland, fair     49 69 79 84
//   Built-up: residential, ~65 % impervious       77 85 90 92
//   Bare sand / fill: newly graded, pervious      77 86 91 94
// Soil groups: HiHydroSoil v2.0 (250 m). Dual groups (A/D, B/D, C/D) are
// treated as D (undrained, typical of low coastal ground).
// Water in either year is left out: it is not land that can run off, and
// water filled for building is reported separately as lost open water.
// This is a screening estimate, not a flood model.
// =====================================================================

var ASSET_2014 = 'projects/shining-rampart-514608-s9/assets/lagos_landcover_2014';
var ASSET_2025 = 'projects/shining-rampart-514608-s9/assets/lagos_landcover_2025';
var STORMS = [50, 100, 150];   // daily rainfall depths, mm

var lagos = ee.FeatureCollection('FAO/GAUL/2015/level1')
  .filter(ee.Filter.eq('ADM1_NAME', 'Lagos'));
var aoi = lagos.geometry();

var lc2014 = ee.Image(ASSET_2014).select(0).clip(aoi);
var lc2025 = ee.Image(ASSET_2025).select(0).clip(aoi);
// Scenario: every pixel still wetland/mangrove in 2025 is filled and built on
var lcFill = lc2025.where(lc2025.eq(1), 3);

// Land in both years (no water in 2014 or 2025)
var land = lc2014.neq(0).and(lc2025.neq(0));

// Hydrologic soil group -> index 0 (A) .. 3 (D)
var hsgRaw = ee.Image('projects/sat-io/open-datasets/HiHydroSoilv2_0/Hydrologic_Soil_Group_250m');
var hsg = hsgRaw.remap([1, 2, 3, 4, 11, 12, 13, 14], [0, 1, 2, 3, 3, 3, 3, 3])
  .unmask(2)               // missing soil data: assume group C
  .rename('hsg');

// CN lookup: code = class * 4 + soil index
function cnImage(lc, wetlandSaturated) {
  var wet = wetlandSaturated ? [85, 85, 85, 85] : [30, 55, 70, 77];
  var table = [].concat(
    [100, 100, 100, 100],   // 0 water (not used: masked out)
    wet,                    // 1 wetland / mangrove
    [49, 69, 79, 84],       // 2 other vegetation
    [77, 85, 90, 92],       // 3 built-up
    [77, 86, 91, 94]        // 4 bare sand / fill
  );
  var codes = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19];
  return lc.multiply(4).add(hsg).remap(codes, table).rename('CN').toFloat();
}

function runoff(cn, P) {
  var S = ee.Image(25400).divide(cn).subtract(254);
  var Ia = S.multiply(0.2);
  var q = ee.Image(P).subtract(Ia).pow(2).divide(ee.Image(P).add(S.multiply(0.8)));
  return q.where(ee.Image(P).lte(Ia), 0).rename('Q');
}

// Build one image with every combination, then reduce once
var area = ee.Image.pixelArea().updateMask(land);
var bands = [area.rename('area_m2')];
var names = [];
[false, true].forEach(function (sat) {
  var tag = sat ? 'sat' : 'unsat';
  var cns = {y2014: cnImage(lc2014, sat), y2025: cnImage(lc2025, sat), fill: cnImage(lcFill, sat)};
  Object.keys(cns).forEach(function (k) {
    bands.push(cns[k].multiply(area).rename('cnA_' + tag + '_' + k));
    STORMS.forEach(function (P) {
      var name = 'qV_' + tag + '_' + k + '_' + P;
      // runoff volume in m3 = Q (mm) / 1000 * area (m2)
      bands.push(runoff(cns[k], P).divide(1000).multiply(area).rename(name));
      names.push(name);
    });
  });
});
var stack = ee.Image.cat(bands).updateMask(land);
var sums = stack.reduceRegion({reducer: ee.Reducer.sum(), geometry: aoi, scale: 30,
  maxPixels: 1e10, tileScale: 4});

// Lost open water and wetland (km2), for context
var km2 = ee.Image.pixelArea().divide(1e6);
var fill25 = lc2025.eq(3).or(lc2025.eq(4));
var context = km2.updateMask(lc2014.eq(1).and(fill25)).rename('wetland_filled_km2')
  .addBands(km2.updateMask(lc2014.eq(0).and(fill25)).rename('water_filled_km2'))
  .addBands(km2.updateMask(lc2025.eq(1)).rename('wetland_left_2025_km2'))
  .reduceRegion({reducer: ee.Reducer.sum(), geometry: aoi, scale: 30, maxPixels: 1e10});

// Print a readable table
sums.evaluate(function (s) {
  var A = s.area_m2;
  var lines = ['Land area analysed: ' + (A / 1e6).toFixed(0) + ' km² (water in either year excluded)', ''];
  ['unsat', 'sat'].forEach(function (tag) {
    lines.push(tag === 'unsat' ? '--- Wetlands soak up rain (unsaturated) ---'
                               : '--- Wetlands already saturated ---');
    lines.push('Mean CN: 2014 ' + (s['cnA_' + tag + '_y2014'] / A).toFixed(1) +
               ' | 2025 ' + (s['cnA_' + tag + '_y2025'] / A).toFixed(1) +
               ' | all wetland filled ' + (s['cnA_' + tag + '_fill'] / A).toFixed(1));
    STORMS.forEach(function (P) {
      var v14 = s['qV_' + tag + '_y2014_' + P], v25 = s['qV_' + tag + '_y2025_' + P],
          vF = s['qV_' + tag + '_fill_' + P];
      lines.push(P + ' mm storm: runoff 2014 ' + (v14 / 1e6).toFixed(1) + ' million m³ (' +
        (v14 / A * 1000).toFixed(1) + ' mm), 2025 ' + (v25 / 1e6).toFixed(1) + ' million m³ (+' +
        ((v25 / v14 - 1) * 100).toFixed(0) + '%), all wetland filled ' + (vF / 1e6).toFixed(1) +
        ' million m³ (+' + ((vF / v25 - 1) * 100).toFixed(0) + '% on 2025)');
    });
    lines.push('');
  });
  print(lines.join('\n'));
});
print('Context (km²)', context);
print('Soil groups found (0=A,1=B,2=C,3=D; share of pixels)',
  hsg.clip(aoi).reduceRegion({reducer: ee.Reducer.frequencyHistogram(), geometry: aoi,
    scale: 250, maxPixels: 1e9}));

// Map: extra runoff (mm) from a 100 mm storm, 2025 minus 2014 (unsaturated case)
var dQ = runoff(cnImage(lc2025, false), 100).subtract(runoff(cnImage(lc2014, false), 100))
  .updateMask(land);
Map.centerObject(aoi, 10);
Map.setOptions('SATELLITE');
Map.addLayer(dQ, {min: -20, max: 60, palette: ['2166ac', 'f7f7f7', 'fddbc7', 'ef8a62', 'b2182b']},
  'Extra runoff, 100 mm storm, 2025 vs 2014 (mm)');
Map.addLayer(ee.Image().byte().paint(lagos, 1, 2), {palette: ['ffffff']}, 'Lagos State');

// ---------------- Extra checks (added 11 Dec) ----------------
// 1. Soil-data gaps: share of Lagos land where HiHydroSoil has no value
//    (those pixels were assumed to be group C)
var gap = hsgRaw.mask().not().unmask(1).rename('gap');
print('Soil data missing (share of land, 0-1)',
  gap.updateMask(land).reduceRegion({reducer: ee.Reducer.mean(), geometry: aoi,
    scale: 250, maxPixels: 1e9}));

// 2. Runoff on the converted land only (100 mm storm), mean depth in mm
var toFill = lc2025.eq(3).or(lc2025.eq(4));
var groups = {
  'wetland -> built/sand': lc2014.eq(1).and(toFill),
  'vegetation -> built/sand': lc2014.eq(2).and(toFill)
};
Object.keys(groups).forEach(function (g) {
  var m = groups[g];
  var img = runoff(cnImage(lc2014, false), 100).rename('Q2014_unsat')
    .addBands(runoff(cnImage(lc2025, false), 100).rename('Q2025'))
    .addBands(runoff(cnImage(lc2014, true), 100).rename('Q2014_sat'))
    .updateMask(m);
  print('100 mm storm, mean runoff (mm) on ' + g,
    img.reduceRegion({reducer: ee.Reducer.mean(), geometry: aoi, scale: 30,
      maxPixels: 1e10, tileScale: 4}));
});
