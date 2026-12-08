// =====================================================================
// Where did Lagos' wetlands go? Land cover 2014 vs 2025
// Google Earth Engine App (public viewer) for the Lagos wetland study.
// Author: Asikpo A. Albert (github.com/GeoAlbertX)
// Preprint: https://doi.org/10.31223/X5Z82M
//
// HOW TO USE
// 1. Upload results/data/lagos_landcover_2014.tif and
//    results/data/lagos_landcover_2025.tif as image assets
//    (Code Editor > Assets > NEW > GeoTIFF).
// 2. Put your two asset IDs in ASSET_2014 and ASSET_2025 below.
// 3. Run to test. Then Apps > New App > Publish.
// =====================================================================

// ---------------- settings -------------------------------------------
var ASSET_2014 = 'projects/shining-rampart-514608-s9/assets/lagos_landcover_2014';
var ASSET_2025 = 'projects/shining-rampart-514608-s9/assets/lagos_landcover_2025';

var PREPRINT = 'https://doi.org/10.31223/X5Z82M';
var GITHUB = 'https://github.com/GeoAlbertX/lagos-wetland-reclamation';
var STORYMAP = 'https://storymaps.arcgis.com/stories/ffafbbe317ca40dd8478cdd1a879a65b';

// Classes and colours (same as gee_wetland_change.js)
var NAMES = ['Water', 'Wetland / mangrove', 'Other vegetation', 'Built-up', 'Bare sand / fill'];
var PALETTE = ['1f78b4', '33a02c', 'b2df8a', 'e31a1c', 'fdbf6f'];
var LC_VIS = {min: 0, max: 4, palette: PALETTE};

// ---------------- data -----------------------------------------------
var lagos = ee.FeatureCollection('FAO/GAUL/2015/level1')
  .filter(ee.Filter.eq('ADM1_NAME', 'Lagos'));
var aoi = lagos.geometry();

var lc2014 = ee.Image(ASSET_2014).select(0).rename('class').clip(aoi);
var lc2025 = ee.Image(ASSET_2025).select(0).rename('class').clip(aoi);

// Built-up or sand fill in 2025
var filled2025 = lc2025.eq(3).or(lc2025.eq(4));
// Wetland/mangrove in 2014 that became built-up or sand fill by 2025
var wetLost = lc2014.eq(1).and(filled2025).selfMask();
// Open water in 2014 that became built-up or sand fill (reclamation)
var waterFilled = lc2014.eq(0).and(filled2025).selfMask();
// Any land that became built-up or sand fill (urban growth + reclamation)
var newFill = lc2014.neq(3).and(lc2014.neq(4)).and(filled2025).selfMask();

var outline = ee.Image().byte().paint({featureCollection: lagos, color: 1, width: 2});

// ---------------- maps: split-panel slider -----------------------------
// Start centred on the Lekki–Ajah corridor, where most change happened
var START = {lon: 3.55, lat: 6.48, zoom: 11};
var leftMap = ui.Map({center: START});
var rightMap = ui.Map({center: START});
leftMap.setControlVisibility({layerList: true, zoomControl: true, mapTypeControl: true});
rightMap.setControlVisibility({layerList: true, zoomControl: false, mapTypeControl: false});
leftMap.setOptions('HYBRID');
rightMap.setOptions('HYBRID');

leftMap.addLayer(lc2014, LC_VIS, 'Land cover 2014', true, 0.85);
leftMap.addLayer(outline, {palette: ['ffffff']}, 'Lagos State boundary');

rightMap.addLayer(lc2025, LC_VIS, 'Land cover 2025', true, 0.85);
rightMap.addLayer(newFill, {palette: ['ff7f00']}, 'Any land → built-up or sand (2014–2025)', false);
rightMap.addLayer(waterFilled, {palette: ['ffff00']}, 'Water → built-up or sand', false);
rightMap.addLayer(wetLost, {palette: ['ff00ff']}, 'Wetland → built-up or sand', true);
rightMap.addLayer(outline, {palette: ['ffffff']}, 'Lagos State boundary');

leftMap.add(ui.Label('2014', {fontWeight: 'bold', fontSize: '18px', position: 'bottom-left'}));
rightMap.add(ui.Label('2025', {fontWeight: 'bold', fontSize: '18px', position: 'bottom-right'}));

var split = ui.SplitPanel({firstPanel: leftMap, secondPanel: rightMap,
                           orientation: 'horizontal', wipe: true, style: {stretch: 'both'}});

// ---------------- side panel ------------------------------------------
var panel = ui.Panel({style: {width: '340px', padding: '8px'}});

panel.add(ui.Label("Where did Lagos' wetlands go?",
  {fontSize: '20px', fontWeight: 'bold', margin: '4px 0'}));
panel.add(ui.Label('Land cover of Lagos State in 2014 and 2025, mapped from Landsat 8/9 ' +
  'with Random Forest in Google Earth Engine. Drag the slider to compare the two years.',
  {fontSize: '13px'}));

panel.add(ui.Label('Key results (from the preprint)', {fontWeight: 'bold', margin: '10px 0 4px'}));
panel.add(ui.Label('• About 290 km² became built-up land or sand fill between 2014 and 2025.', {fontSize: '13px'}));
panel.add(ui.Label('• About 33 km² of that was wetland or mangrove (provisional).', {fontSize: '13px'}));
panel.add(ui.Label('• Map accuracy: 95.5 % (2014) and 86.8 % (2025).', {fontSize: '13px'}));
panel.add(ui.Label('Note: the pink change layer compares the two published maps directly, so its ' +
  'area differs slightly from the preprint figures, which come from a paired analysis. ' +
  'Wetland and vegetation are often confused, so treat small patches with care.',
  {fontSize: '11px', color: '666666'}));

// Legend
panel.add(ui.Label('Legend', {fontWeight: 'bold', margin: '10px 0 4px'}));
function legendRow(colour, name) {
  return ui.Panel([
    ui.Label('', {backgroundColor: '#' + colour, padding: '8px', margin: '2px 6px 2px 0'}),
    ui.Label(name, {margin: '4px 0', fontSize: '13px'})
  ], ui.Panel.Layout.flow('horizontal'));
}
for (var i = 0; i < NAMES.length; i++) { panel.add(legendRow(PALETTE[i], NAMES[i])); }
panel.add(legendRow('ff00ff', 'Wetland → built-up or sand'));
panel.add(legendRow('ffff00', 'Water → built-up or sand'));
panel.add(legendRow('ff7f00', 'Any land → built-up or sand'));

// Click inspector
panel.add(ui.Label('Click the map', {fontWeight: 'bold', margin: '10px 0 4px'}));
var inspector = ui.Label('Click anywhere in Lagos to see its land cover in 2014 and 2025.',
  {fontSize: '13px'});
panel.add(inspector);

function onClick(coords) {
  inspector.setValue('Loading…');
  var pt = ee.Geometry.Point([coords.lon, coords.lat]);
  var vals = lc2014.rename('y2014').addBands(lc2025.rename('y2025'))
    .reduceRegion({reducer: ee.Reducer.first(), geometry: pt, scale: 30});
  vals.evaluate(function (v) {
    if (!v || v.y2014 === null || v.y2025 === null) {
      inspector.setValue('Outside the mapped area.');
      return;
    }
    var a = NAMES[v.y2014], b = NAMES[v.y2025];
    inspector.setValue('2014: ' + a + '\n2025: ' + b + (a === b ? '\n(no change)' : '\n(changed)') +
      '\nLat ' + coords.lat.toFixed(4) + ', Lon ' + coords.lon.toFixed(4));
  });
}
leftMap.onClick(onClick);
rightMap.onClick(onClick);
inspector.style().set('whiteSpace', 'pre');

// Button to jump back to Lagos at any time
panel.add(ui.Button({label: 'Zoom to Lagos', onClick: function () { goToLagos(); },
  style: {margin: '10px 0 0'}}));

// Links
panel.add(ui.Label('Read more', {fontWeight: 'bold', margin: '10px 0 4px'}));
panel.add(ui.Label('Preprint (EarthArXiv)', {fontSize: '13px'}, PREPRINT));
panel.add(ui.Label('Code and data (GitHub)', {fontSize: '13px'}, GITHUB));
panel.add(ui.Label('Story map for non-specialists', {fontSize: '13px'}, STORYMAP));
panel.add(ui.Label('By Asikpo A. Albert · Lagos, Nigeria', {fontSize: '11px', color: '666666', margin: '10px 0 0'}));

// ---------------- layout ----------------------------------------------
ui.root.clear();
ui.root.setLayout(ui.Panel.Layout.flow('horizontal'));
ui.root.add(panel);
ui.root.add(split);

// Link the two maps, then zoom to Lagos.
var linker = ui.Map.Linker([leftMap, rightMap]);
function goToLagos() {
  leftMap.setCenter(START.lon, START.lat, START.zoom);
  rightMap.setCenter(START.lon, START.lat, START.zoom);
}
goToLagos();
// The maps only get their size after the page draws them; a centre set
// before that is ignored, so set it again after a short delay.
ui.util.setTimeout(goToLagos, 500);
ui.util.setTimeout(goToLagos, 1500);

