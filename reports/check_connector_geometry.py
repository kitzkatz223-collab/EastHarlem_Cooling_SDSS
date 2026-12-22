from osgeo import ogr

ogr.UseExceptions()

network_ds = ogr.Open(
    "data/processed/east_harlem_pedestrian_network.gpkg"
)
network = network_ds.GetLayerByName("pedestrian_network")

connector_ds = ogr.Open(
    "data/processed/cooling_center_access_connectors.gpkg"
)
connectors = connector_ds.GetLayerByName("access_connectors")

segments = {}

for feature in network:
    segments[feature["SegmentID"]] = feature.GetGeometryRef().Clone()

print("FACILITY CONNECTOR GEOMETRY CHECK")
print("---------------------------------")

for feature in connectors:
    connector = feature.GetGeometryRef()
    target_id = feature["segment_id"]
    target = segments.get(target_id)

    if target is None:
        print(target_id, "TARGET SEGMENT NOT FOUND")
        continue

    network_endpoint = connector.GetPoint(1)
    point = ogr.Geometry(ogr.wkbPoint)
    point.AddPoint(network_endpoint[0], network_endpoint[1])

    distance = point.Distance(target)

    print(
        feature["facility_id"],
        feature["facility_name"],
        target_id,
        f"{distance:.6f} ft"
    )
