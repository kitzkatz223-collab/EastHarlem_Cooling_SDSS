from osgeo import ogr
from collections import defaultdict, deque
import csv
import os

source = "data/processed/east_harlem_pedestrian_network.gpkg"
output_dir = "reports"

ds = ogr.Open(source, 0)
if ds is None:
    raise RuntimeError(f"Could not open {source}")

layer = ds.GetLayerByName("pedestrian_network")
if layer is None:
    raise RuntimeError("Layer pedestrian_network not found")

# Each vertex is a (node ID, vertical level) pair.
adjacency = defaultdict(list)
segments = {}

for feature in layer:
    if feature.GetField("SegmentTyp") != "U":
        continue

    segment_id = str(feature.GetField("SegmentID"))
    from_vertex = (
        str(feature.GetField("NodeIDFrom")),
        str(feature.GetField("NodeLevelF"))
    )
    to_vertex = (
        str(feature.GetField("NodeIDTo")),
        str(feature.GetField("NodeLevelT"))
    )

    length = float(feature.GetField("SHAPE_Length"))

    segments[segment_id] = {
        "from": from_vertex,
        "to": to_vertex,
        "length_ft": length,
        "street": feature.GetField("Street") or ""
    }

    adjacency[from_vertex].append((to_vertex, segment_id))
    adjacency[to_vertex].append((from_vertex, segment_id))

# Identify connected components by traversing vertices.
visited = set()
component_rows = []
segment_component = {}

component_id = 0

for start in adjacency:
    if start in visited:
        continue

    component_id += 1
    queue = deque([start])
    visited.add(start)

    component_vertices = set()
    component_segments = set()

    while queue:
        vertex = queue.popleft()
        component_vertices.add(vertex)

        for neighbor, segment_id in adjacency[vertex]:
            component_segments.add(segment_id)

            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)

    total_length = sum(
        segments[sid]["length_ft"]
        for sid in component_segments
    )

    for sid in component_segments:
        segment_component[sid] = component_id

    component_rows.append({
        "component_id": component_id,
        "vertices": len(component_vertices),
        "segments": len(component_segments),
        "length_ft": round(total_length, 1),
        "length_mi": round(total_length / 5280, 4)
    })

# Export component summary.
summary_path = os.path.join(
    output_dir, "level_aware_component_summary.csv"
)

with open(summary_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=[
            "component_id", "vertices", "segments",
            "length_ft", "length_mi"
        ]
    )
    writer.writeheader()
    writer.writerows(
        sorted(component_rows, key=lambda x: x["segments"], reverse=True)
    )

# Export segment-to-component membership.
membership_path = os.path.join(
    output_dir, "level_aware_segment_components.csv"
)

with open(membership_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow([
        "SegmentID", "Street", "component_id",
        "from_node", "from_level", "to_node", "to_level",
        "length_ft"
    ])

    for sid, data in sorted(segments.items()):
        writer.writerow([
            sid,
            data["street"],
            segment_component[sid],
            data["from"][0],
            data["from"][1],
            data["to"][0],
            data["to"][1],
            round(data["length_ft"], 1)
        ])

print("Level-aware network analysis complete")
print("Segments:", len(segments))
print("Vertices:", len(adjacency))
print("Connected components:", len(component_rows))
print("\nLargest components:")

for row in sorted(
    component_rows,
    key=lambda x: x["segments"],
    reverse=True
)[:10]:
    print(row)

print("\nCreated:")
print(summary_path)
print(membership_path)

