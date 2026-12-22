from osgeo import ogr
import csv

ogr.UseExceptions()

points_ds = ogr.Open("data/processed/cooling_centers_cd11.gpkg")
network_ds = ogr.Open("data/processed/east_harlem_pedestrian_network.gpkg")

points = points_ds.GetLayer(0)
network = network_ds.GetLayer(0)

segments = []

for segment in network:
    segments.append({
        "id": segment.GetField("SegmentID"),
        "street": segment.GetField("Street"),
        "scope": segment.GetField("network_scope"),
        "geometry": segment.GetGeometryRef().Clone()
    })

output = []

for facility in points:
    point = facility.GetGeometryRef()

    nearest = min(
        segments,
        key=lambda s: point.Distance(s["geometry"])
    )

    distance_ft = point.Distance(nearest["geometry"])

    output.append({
        "facility_id": facility.GetField("facility_id"),
        "facility_name": facility.GetField("facility_name"),
        "nearest_segment_id": nearest["id"],
        "nearest_street": nearest["street"],
        "network_scope": nearest["scope"],
        "distance_ft": round(distance_ft, 2),
        "distance_m": round(distance_ft * 0.3048006096, 2)
    })

with open(
    "data/processed/cd11_network_proximity_check.csv",
    "w",
    newline="",
    encoding="utf-8"
) as f:
    writer = csv.DictWriter(f, fieldnames=output[0].keys())
    writer.writeheader()
    writer.writerows(output)

print("Facilities checked:", len(output))
print("Minimum distance (ft):", min(r["distance_ft"] for r in output))
print("Maximum distance (ft):", max(r["distance_ft"] for r in output))
print("\nFacility distances:")

for r in sorted(output, key=lambda x: x["distance_ft"]):
    print(
        f'{r["facility_id"]:>2} | '
        f'{r["distance_ft"]:7.2f} ft | '
        f'{r["nearest_segment_id"]} | '
        f'{r["nearest_street"]} | '
        f'{r["facility_name"]}'
    )

print("\nCreated: data/processed/cd11_network_proximity_check.csv")
