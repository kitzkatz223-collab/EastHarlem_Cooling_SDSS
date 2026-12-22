
from osgeo import ogr
from collections import defaultdict
import csv
import heapq
import os
from shapely import wkb
from shapely.geometry import Point
ogr.UseExceptions()

NETWORK = "data/processed/east_harlem_pedestrian_network.gpkg"
CONNECTORS = "data/processed/cooling_center_access_connectors.gpkg"
FACILITIES = "data/processed/cooling_centers_cd11.gpkg"

OUT_DIR = "data/processed"
REPORT_DIR = "reports"

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(REPORT_DIR, exist_ok=True)

# Open source layers.
nds = ogr.Open(NETWORK)
cds = ogr.Open(CONNECTORS)
fds = ogr.Open(FACILITIES)

if not nds or not cds or not fds:
    raise RuntimeError("Could not open one or more input GeoPackages.")

network = nds.GetLayerByName("pedestrian_network")
connectors = cds.GetLayerByName("access_connectors")
facilities = fds.GetLayerByName("cooling_centers_cd11")

# Read primary candidate segments and retain their geometries.
segments = {}

for feature in network:
    if feature["SegmentTyp"] != "U":
        continue

    sid = str(feature["SegmentID"])
    geom = feature.GetGeometryRef().Clone()

    segments[sid] = {
        "geometry": geom,
        "from": (
            str(feature["NodeIDFrom"]),
            str(feature["NodeLevelF"])
        ),
        "to": (
            str(feature["NodeIDTo"]),
            str(feature["NodeLevelT"])
        ),
        "length": float(feature["SHAPE_Length"]),
        "street": feature["Street"] or ""
    }

# Read facility records.
facility_records = {}

for feature in facilities:
    fid = str(feature["facility_id"])
    facility_records[fid] = {
        "name": feature["facility_name"],
        "address": feature["address"]
    }

# Read connector records and calculate the attachment position
# along each target geometry.
attachments = {}

for feature in connectors:
    fid = str(feature["facility_id"])
    sid = str(feature["segment_id"])

    if fid not in facility_records:
        raise RuntimeError(f"Facility {fid} missing from point layer.")

    if sid not in segments:
        raise RuntimeError(f"Target segment {sid} is not a U segment.")

    connector = feature.GetGeometryRef()
    target = segments[sid]["geometry"]

    # Connector endpoint 1 is the network-side endpoint.
    p = connector.GetPoint(1)
    point = ogr.Geometry(ogr.wkbPoint)
    point.AddPoint(p[0], p[1])

    distance = point.Distance(target)

    if distance > 0.01:
        raise RuntimeError(
            f"Connector {fid} misses segment {sid}: {distance:.4f} ft"
        )

    # Calculate distance along the target road segment.
    line = wkb.loads(bytes(target.ExportToWkb()))
    shapely_point = Point(p[0], p[1])
    measure = line.project(shapely_point)
    attachments[fid] = {
        "segment_id": sid,
        "measure": measure,
        "connector_length": float(feature["offset_ft"]),
        "status": feature["status"]
    }

if len(attachments) != 10:
    raise RuntimeError(
        f"Expected 10 facility connectors, found {len(attachments)}."
    )

# Build split positions for each target segment.
splits = defaultdict(list)

for fid, item in attachments.items():
    splits[item["segment_id"]].append((item["measure"], fid))

# Graph adjacency: vertex -> list of (neighbor, distance, edge type).
adjacency = defaultdict(list)
street_edges = []
access_edges = []

def add_edge(a, b, distance, edge_type, edge_id):
    adjacency[a].append((b, distance, edge_type, edge_id))
    adjacency[b].append((a, distance, edge_type, edge_id))

# Build the street graph, splitting target segments at attachment points.
for sid, data in segments.items():
    geom = data["geometry"]
    total_length = geom.Length()

    positions = [(0.0, data["from"])]

    for measure, fid in sorted(splits.get(sid, [])):
        positions.append((measure, ("FACILITY", fid)))

    positions.append((total_length, data["to"]))

    # Avoid zero-length pieces and duplicate split measures.
    clean_positions = []
    for measure, vertex in positions:
        if clean_positions and abs(measure - clean_positions[-1][0]) < 0.001:
            if vertex[0] == "FACILITY":
                clean_positions[-1] = (measure, vertex)
            continue
        clean_positions.append((measure, vertex))

    for index in range(len(clean_positions) - 1):
        start_measure, start_vertex = clean_positions[index]
        end_measure, end_vertex = clean_positions[index + 1]

        distance = end_measure - start_measure

        if distance <= 0:
            continue

        edge_id = f"{sid}_{index + 1}"

        add_edge(
            start_vertex,
            end_vertex,
            distance,
            "STREET_CANDIDATE",
            edge_id
        )

        street_edges.append({
            "edge_id": edge_id,
            "segment_id": sid,
            "street": data["street"],
            "from_vertex": str(start_vertex),
            "to_vertex": str(end_vertex),
            "length_ft": distance,
            "edge_type": "STREET_CANDIDATE",
            "access_status": "LION candidate; not field verified"
        })



# Connect each street attachment to its cooling-center vertex.
for fid, item in attachments.items():

    attachment_vertex = ("ATTACHMENT", fid)
    facility_vertex = ("FACILITY", fid)

    access_length = item["connector_length"]

    if access_length <= 0:
        raise RuntimeError(
            f"Invalid connector length for facility {fid}: "
            f"{access_length}"
        )

    # Add the connector to the routing graph.
    add_edge(
        attachment_vertex,
        facility_vertex,
        access_length,
        "FACILITY_ACCESS",
        f"ACCESS_{fid}"
    )

    access_edges.append({
        "edge_id": f"ACCESS_{fid}",
        "facility_id": fid,
        "facility_name": facility_records[fid]["name"],
        "segment_id": item["segment_id"],
        "length_ft": access_length,
        "edge_type": "FACILITY_ACCESS",
        "access_status": "UNVERIFIED proximity connector"
    })
# Export edge inventory.
edge_path = os.path.join(OUT_DIR, "provisional_routing_edges.csv")

with open(edge_path, "w", newline="", encoding="utf-8") as f:
    fields = [
        "edge_id", "segment_id", "street",
        "from_vertex", "to_vertex", "length_ft",
        "edge_type", "access_status"
    ]
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(street_edges)

access_path = os.path.join(OUT_DIR, "provisional_facility_access_edges.csv")

with open(access_path, "w", newline="", encoding="utf-8") as f:
    fields = [
        "edge_id", "facility_id", "facility_name",
        "segment_id", "length_ft", "edge_type", "access_status"
    ]
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(access_edges)

# Report graph structure.
print("PROVISIONAL ROUTING GRAPH")
print("-------------------------")
print("Candidate street segments:", len(segments))
print("Facility access edges:", len(access_edges))
print("Street graph vertices:", len(adjacency))
print("Street graph edges:", len(street_edges))
print("Facilities:", len(facility_records))
print()
print("Facility attachment checks:")

for fid in sorted(attachments, key=int):
    item = attachments[fid]
    print(
        fid,
        facility_records[fid]["name"],
        "| segment:", item["segment_id"],
        "| offset:", f"{item['connector_length']:.2f} ft",
        "|", item["status"]
    )

print()
print("Created:")
print(edge_path)
print(access_path)
