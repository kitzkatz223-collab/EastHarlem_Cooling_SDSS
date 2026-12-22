from osgeo import ogr
import csv

points_path = "data/processed/cooling_centers_2263.gpkg"
boundary_path = "data/processed/community_district_11.gpkg"
output_path = "data/processed/cooling_center_district_classification.csv"

points_ds = ogr.Open(points_path)
boundary_ds = ogr.Open(boundary_path)

points_layer = points_ds.GetLayer(0)
boundary_layer = boundary_ds.GetLayer(0)

boundary_feature = boundary_layer.GetNextFeature()
boundary = boundary_feature.GetGeometryRef().Clone()

results = []

for feature in points_layer:
    point = feature.GetGeometryRef()

    if boundary.Contains(point):
        status = "INSIDE"
    elif boundary.Intersects(point):
        status = "ON_BOUNDARY"
    else:
        status = "OUTSIDE"

    results.append({
        "facility_id": feature.GetField("facility_id"),
        "facility_name": feature.GetField("facility_name"),
        "district_status": status
    })

with open(output_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["facility_id", "facility_name", "district_status"]
    )
    writer.writeheader()
    writer.writerows(results)

counts = {}
for row in results:
    counts[row["district_status"]] = (
        counts.get(row["district_status"], 0) + 1
    )

print(f"Facilities classified: {len(results)}")
for status in ["INSIDE", "ON_BOUNDARY", "OUTSIDE"]:
    print(f"{status}: {counts.get(status, 0)}")

print(f"\nCreated: {output_path}\n")

for row in results:
    print(
        f'{row["facility_id"]:>2} | '
        f'{row["district_status"]:<11} | '
        f'{row["facility_name"]}'
    )
