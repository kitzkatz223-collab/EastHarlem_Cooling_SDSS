import csv
import ast
import os
from osgeo import ogr, osr

# --------------------------------------------------
# INPUTS AND OUTPUT
# --------------------------------------------------

NETWORK_FILE = "data/processed/east_harlem_pedestrian_network.gpkg"
CONNECTOR_FILE = "data/processed/cooling_center_access_connectors.gpkg"
ACCESSIBILITY_FILE = "reports/cooling_center_node_accessibility.csv"
OUTPUT_FILE = "data/processed/cooling_center_accessibility_vertices.gpkg"

# --------------------------------------------------
# CRS
# --------------------------------------------------

srs = osr.SpatialReference()
srs.ImportFromEPSG(2263)

# --------------------------------------------------
# ORIGINAL NETWORK VERTEX COORDINATES
# --------------------------------------------------

driver = ogr.GetDriverByName("GPKG")

network_ds = ogr.Open(NETWORK_FILE, 0)
network_layer = network_ds.GetLayerByName("pedestrian_network")

vertices = {}

for feature in network_layer:
    if feature.GetField("SegmentTyp") != "U":
        continue

    from_id = feature.GetField("NodeIDFrom")
    to_id = feature.GetField("NodeIDTo")
    from_level = feature.GetField("NodeLevelF")
    to_level = feature.GetField("NodeLevelT")

    geom = feature.GetGeometryRef()

    # Use first and last coordinates of the line.
    line = geom.GetGeometryRef(0) if geom.GetGeometryCount() else geom

    start = line.GetPoint(0)
    end = line.GetPoint(line.GetPointCount() - 1)

    vertices[(from_id, from_level)] = (start[0], start[1])
    vertices[(to_id, to_level)] = (end[0], end[1])

network_ds = None

print("Original network vertices:", len(vertices))

# --------------------------------------------------
# FACILITY ATTACHMENT COORDINATES
# --------------------------------------------------

connector_ds = ogr.Open(CONNECTOR_FILE, 0)
connector_layer = connector_ds.GetLayerByName("access_connectors")

facility_vertices = {}

for feature in connector_layer:
    facility_id = str(feature.GetField("facility_id"))
    geom = feature.GetGeometryRef()

    # Connector coordinate order:
    # first = facility point
    # second = network attachment point
    point = geom.GetPoint(1)

    key = ("FACILITY", facility_id)
    facility_vertices[key] = (point[0], point[1])

connector_ds = None

vertices.update(facility_vertices)

print("Facility attachment vertices:", len(facility_vertices))
print("Total graph vertices:", len(vertices))

# --------------------------------------------------
# ACCESSIBILITY RESULTS
# --------------------------------------------------

accessibility = {}

with open(ACCESSIBILITY_FILE, newline="") as f:
    reader = csv.DictReader(f)

    for row in reader:
        key = (
            row["node_id"],
            row["node_level"]
        )

        accessibility[key] = row

# --------------------------------------------------
# CREATE OUTPUT GEOPACKAGE
# --------------------------------------------------

if os.path.exists(OUTPUT_FILE):
    driver.DeleteDataSource(OUTPUT_FILE)

out_ds = driver.CreateDataSource(OUTPUT_FILE)

layer = out_ds.CreateLayer(
    "accessibility_vertices",
    srs,
    ogr.wkbPoint
)

fields = [
    ("vertex_type", ogr.OFTString),
    ("node_id", ogr.OFTString),
    ("node_level", ogr.OFTString),
    ("facility_id", ogr.OFTString),
    ("facility_name", ogr.OFTString),
    ("network_distance_ft", ogr.OFTReal),
    ("walking_distance_miles", ogr.OFTReal),
    ("walking_minutes", ogr.OFTReal),
    ("access_status", ogr.OFTString)
]

for name, field_type in fields:
    field = ogr.FieldDefn(name, field_type)
    layer.CreateField(field)

# --------------------------------------------------
# WRITE POINT FEATURES
# --------------------------------------------------

for key, coordinates in vertices.items():

    x, y = coordinates

    feature = ogr.Feature(layer.GetLayerDefn())

    if key[0] == "FACILITY":
        feature.SetField("vertex_type", "FACILITY_ATTACHMENT")
        feature.SetField("facility_id", key[1])
        feature.SetField("access_status", "UNVERIFIED proximity connector")
    else:
        feature.SetField("vertex_type", "STREET_NETWORK")
        feature.SetField("node_id", key[0])
        feature.SetField("node_level", key[1])

    row = accessibility.get(key)

    if row:
        feature.SetField("facility_id",
                         row["nearest_facility_id"])
        feature.SetField("facility_name",
                         row["nearest_facility_name"])
        feature.SetField("network_distance_ft",
                         float(row["network_distance_ft"]))
        feature.SetField("walking_distance_miles",
                         float(row["walking_distance_miles"]))
        feature.SetField("walking_minutes",
                         float(row["walking_minutes"]))

    point = ogr.Geometry(ogr.wkbPoint)
    point.AddPoint_2D(x, y)
    feature.SetGeometry(point)

    layer.CreateFeature(feature)
    feature = None

out_ds = None

print("Created:", OUTPUT_FILE)
print("Features written:", len(vertices))
