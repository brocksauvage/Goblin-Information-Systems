"""Build a Folium map from the local tile pyramid (levels 0-5).

Tiles live at tiles/{z}/{x}/{y}.jpg and form a square 2^z x 2^z grid per
zoom level. We use a non-geographic CRS (Simple) because these are image
tiles, not geographic data, and cap the zoom at level 7.
"""
import json
import math
import os

import folium

MIN_ZOOM = 1
MAX_ZOOM = 7
TILE_SIZE = 256

# QGIS exports GeoJSON in WGS84 (lon/lat degrees). Our tiles fill the square
# EPSG:3857 (Web Mercator) extent, which the Simple CRS maps linearly onto
# lng [0, TILE_SIZE] / lat [0, -TILE_SIZE]. So to place a digitized feature we
# go WGS84 -> Web Mercator -> Simple image space.
WEB_MERCATOR_R = 6378137.0
WORLD = math.pi * WEB_MERCATOR_R  # half-width of the 3857 extent (meters)


def _wgs84_to_simple(lon, lat):
    x = math.radians(lon) * WEB_MERCATOR_R
    y = math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)) * WEB_MERCATOR_R
    lng_s = (x + WORLD) / (2 * WORLD) * TILE_SIZE          # -> [0, TILE_SIZE]
    lat_s = (y - WORLD) / (2 * WORLD) * TILE_SIZE          # -> [-TILE_SIZE, 0]
    return [lng_s, lat_s]


def _transform_coords(coords):
    """Recursively remap a GeoJSON coordinate array (point/line/polygon)."""
    if coords and isinstance(coords[0], (int, float)):
        return _wgs84_to_simple(coords[0], coords[1])
    return [_transform_coords(c) for c in coords]


def load_simple_geojson(path):
    """Load a WGS84 GeoJSON file and reproject it into the map's Simple space."""
    with open(path) as f:
        data = json.load(f)
    for feat in data.get("features", []):
        geom = feat.get("geometry")
        if geom and geom.get("coordinates") is not None:
            geom["coordinates"] = _transform_coords(geom["coordinates"])
    data.pop("crs", None)  # coordinates are no longer WGS84
    return data

# With L.CRS.Simple the zoom-0 tile (0,0) covers map coordinates
# lng [0, TILE_SIZE] and lat [0, -TILE_SIZE]; the whole image occupies that
# same region at every zoom level, so the bounds are constant.
SOUTH, WEST = -TILE_SIZE, 0
NORTH, EAST = 0, TILE_SIZE
BOUNDS = [[SOUTH, WEST], [NORTH, EAST]]  # [[south, west], [north, east]]

m = folium.Map(
    location=[SOUTH / 2, EAST / 2],  # center of the image
    zoom_start=2,
    min_zoom=MIN_ZOOM,
    max_zoom=MAX_ZOOM,
    crs="Simple",
    tiles=None,
    # Constrain panning to the image. max_bounds=True alone would use folium's
    # geographic defaults (lat [-90,90], lng [-180,180]), which don't match our
    # Simple-CRS coordinates and would lock dragging once zoomed in.
    max_bounds=True,
    min_lat=SOUTH,
    max_lat=NORTH,
    min_lon=WEST,
    max_lon=EAST,
)

folium.TileLayer(
    tiles="tiles/{z}/{x}/{y}.jpg",
    attr="Eberron tiles",
    name="Eberron",
    min_zoom=MIN_ZOOM,
    max_zoom=MAX_ZOOM,
    max_native_zoom=MAX_ZOOM,
    tile_size=TILE_SIZE,
    no_wrap=True,
    tms=False,
).add_to(m)

# Digitized feature layers (exported from QGIS as WGS84 GeoJSON). Each is
# optional -- loaded only if the file exists -- so this scales to lines and
# polygons as you draw them.
POPUP_FIELDS = ["name", "category", "description"]

if os.path.exists("points.geojson"):
    folium.GeoJson(
        load_simple_geojson("points.geojson"),
        name="Points",
        marker=folium.Marker(icon=folium.Icon(color="red", icon="info-sign")),
        popup=folium.GeoJsonPopup(fields=POPUP_FIELDS),
        tooltip=folium.GeoJsonTooltip(fields=["name"]),
    ).add_to(m)

folium.LayerControl().add_to(m)

m.fit_bounds(BOUNDS)

m.save("folium_map.html")
print("Wrote folium_map.html")
