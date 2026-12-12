"""Land-cover classes used in every map of the study."""

#: Class code -> name (same codes as the Earth Engine script gee_wetland_change.js)
CLASS_NAMES = {
    0: "Water",
    1: "Wetland / mangrove",
    2: "Other vegetation",
    3: "Built-up",
    4: "Bare sand / fill",
}

#: Class code -> hex colour (same palette as the Earth Engine App and the figures)
CLASS_COLOURS = {
    0: "#1f78b4",
    1: "#33a02c",
    2: "#b2df8a",
    3: "#e31a1c",
    4: "#fdbf6f",
}

#: Classes counted as "built-up or sand fill" (urban land) in the change analysis
URBAN = (3, 4)
