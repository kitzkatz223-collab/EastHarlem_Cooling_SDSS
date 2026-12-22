from osgeo import ogr, osr
import math
import os

ogr.UseExceptions()

POINTS = "data/processed/cooling_centers_cd11.gpkg"
NETWORK = "data/processed/east_harlem_pedestrian_network.gpkg"
OUTPUT = "data/processed/cooling_center_access_connectors.gpkg"

def closest_point(point, geometry):
    px, py = point.GetX(), point.GetY()
    best_d2 = float("inf")
    best_xy = None

    parts = (
        [geometry.GetGeometryRef(i)
         for i in range(geometry.GetGeometryCount())]
        if geometry.GetGeometryCount() > 0 else [geometry]
    )

    for part in parts:
        for i in range(part.GetPointCount() - 1):
            x1, y1, *_ = part.GetPoint(i)
            x2, y2, *_ = part.GetPoint(i + 1)
            vx, vy = x2 - x1, y2 - y1
            length2 = vx * vx + vy * vy

            t = 0 if length2 == 0 else (
                (px - x1) * vx + (py - y1) * vy
            ) / length2
            t = max(0, min(1, t))

            x = x1 + t * vx
            y = y1 + t * vy
            d2 = (x - px) ** 2 + (y - py) ** 2

            if d2 < best_d2:
                best_d2 = d2
                best_xy = (x, y)

    return best_xy, math.sqrt(best_d2)

points_ds = ogr.Open(POINTS)
network_ds = ogr.Open(NETWORK)
points = points_ds.GetLayer(0)
network = network_ds.GetLayer(0)

segments = []
for feature in network:
    segments.append({
        "id": str(feature.GetField("SegmentID")),
        "street": str(feature.GetField("Street") or ""),
        "geometry": feature.GetGeometryRef().Clone()
    })

driver = ogr.GetDriverByName("GPKG")
if os.path.exists(OUTPUT):
    driver.DeleteDataSource(OUTPUT)

out_ds = driver.CreateDataSource(OUTPUT)
srs = points.GetSpatialRef()
out_layer = out_ds.CreateLayer(
    "access_connectors", srs, ogr.wkbLineString
)

fields = [
    ("facility_id", ogr.OFTInteger),
    ("facility_name", ogr.OFTString),
    ("segment_id", ogr.OFTString),
    ("street", ogr.OFTString),
    ("offset_ft", ogr.OFTReal),
    ("status", ogr.OFTString),
]

for name, field_type in fields:
    out_layer.CreateField(ogr.FieldDefn(name, field_type))

for facility in points:
    point = facility.GetGeometryRef()
    nearest = min(
        segments,
        key=lambda s: point.Distance(s["geometry"])
    )
    (nx, ny), distance = closest_point(
        point, nearest["geometry"]
    )

    line = ogr.Geometry(ogr.wkbLineString)
    line.AddPoint(point.GetX(), point.GetY())
    line.AddPoint(nx, ny)

    output_feature = ogr.Feature(out_layer.GetLayerDefn())
    output_feature.SetField(
        "facility_id", int(facility.GetField("facility_id"))
    )
    output_feature.SetField(
        "facility_name", facility.GetField("facility_name")
    )
    output_feature.SetField("segment_id", nearest["id"])
    output_feature.SetField("street", nearest["street"])
    output_feature.SetField("offset_ft", round(distance, 2))
    output_feature.SetField(
        "status", "UNVERIFIED proximity connector"
    )
    output_feature.SetGeometry(line)
    out_layer.CreateFeature(output_feature)

    output_feature = None
    line = None

print("Created:", OUTPUT)
print("Connectors:", out_layer.GetFeatureCount())
print("CRS: EPSG:2263")
print("Status: UNVERIFIED proximity connectors; not walking routes")

out_ds = None
network_ds = None
points_ds = None
