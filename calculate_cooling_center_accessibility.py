
import csv
import ast
import heapq
import os
from collections import defaultdict

# ------------------------------------------
# CONFIGURATION
# ------------------------------------------

STREET_FILE = "data/processed/provisional_routing_edges.csv"
ACCESS_FILE = "data/processed/provisional_facility_access_edges.csv"

OUTPUT_DIR = "reports"

WALKING_SPEED_MPH = 3.0
WALKING_THRESHOLDS_MIN = [5, 10, 15]

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ------------------------------------------
# LOAD STREET NETWORK
# ------------------------------------------

adjacency = defaultdict(list)

with open(STREET_FILE, newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)

    for row in reader:
        start = ast.literal_eval(row["from_vertex"])
        end = ast.literal_eval(row["to_vertex"])

        distance = float(row["length_ft"])

        adjacency[start].append((end, distance))
        adjacency[end].append((start, distance))

print("Street network loaded")
print("Vertices:", len(adjacency))

# ------------------------------------------
# LOAD FACILITY ACCESS CONNECTIONS
# ------------------------------------------

facilities = []

with open(ACCESS_FILE, newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)

    for row in reader:
        facilities.append({
            "facility_id": row["facility_id"],
            "facility_name": row["facility_name"],
            "segment_id": row["segment_id"],
            "access_distance": float(row["length_ft"])
        })

# ------------------------------------------
# FIND FACILITY ATTACHMENT VERTICES
# ------------------------------------------

# The graph builder splits each facility's target
# street segment at its facility attachment point.
# Therefore, the facility vertex is:
# ("FACILITY", facility_id)

facility_vertices = {}

for facility in facilities:
    vertex = ("FACILITY", facility["facility_id"])

    if vertex not in adjacency:
        raise RuntimeError(
            f"Facility vertex missing from graph: {vertex}"
        )

    facility_vertices[facility["facility_id"]] = vertex

# ------------------------------------------
# DIJKSTRA SHORTEST PATH
# ------------------------------------------

def shortest_paths(start):

    distances = {start: 0.0}
    queue = [(0.0, start)]

    while queue:

        current_distance, current_vertex = heapq.heappop(queue)

        if current_distance > distances[current_vertex]:
            continue

        for neighbor, edge_distance in adjacency[current_vertex]:

            new_distance = current_distance + edge_distance

            if new_distance < distances.get(neighbor, float("inf")):

                distances[neighbor] = new_distance

                heapq.heappush(
                    queue,
                    (new_distance, neighbor)
                )

    return distances

# ------------------------------------------
# CALCULATE ACCESSIBILITY TO ALL FACILITIES
# ------------------------------------------

facility_distance_maps = {}

for facility in facilities:

    fid = facility["facility_id"]

    print("Calculating:", facility["facility_name"])

    facility_distance_maps[fid] = shortest_paths(
        facility_vertices[fid]
    )

# ------------------------------------------
# CALCULATE NEAREST FACILITY FOR EACH VERTEX
# ------------------------------------------

results = []

for vertex in adjacency:

    nearest_distance = float("inf")
    nearest_facility = None

    for facility in facilities:

        fid = facility["facility_id"]

        street_distance = facility_distance_maps[fid].get(
            vertex,
            float("inf")
        )

        total_distance = (
            street_distance + facility["access_distance"]
        )

        if total_distance < nearest_distance:

            nearest_distance = total_distance
            nearest_facility = facility

    if nearest_facility is None or nearest_distance == float("inf"):
        continue

    walking_minutes = (
        nearest_distance /
        (WALKING_SPEED_MPH * 5280 / 60)
    )

    results.append({
        "node_id": vertex[0],
        "node_level": vertex[1],
        "nearest_facility_id": nearest_facility["facility_id"],
        "nearest_facility_name": nearest_facility["facility_name"],
        "network_distance_ft": round(nearest_distance, 2),
        "walking_distance_miles": round(nearest_distance / 5280, 3),
        "walking_minutes": round(walking_minutes, 2)
    })
# ------------------------------------------
# EXPORT NODE ACCESSIBILITY
# ------------------------------------------

output_file = os.path.join(
    OUTPUT_DIR,
    "cooling_center_node_accessibility.csv"
)

with open(output_file, "w", newline="", encoding="utf-8") as f:

    fields = [
        "node_id",
        "node_level",
        "nearest_facility_id",
        "nearest_facility_name",
        "network_distance_ft",
        "walking_distance_miles",
        "walking_minutes"
    ]

    writer = csv.DictWriter(f, fieldnames=fields)

    writer.writeheader()
    writer.writerows(results)

# ------------------------------------------
# SUMMARIZE WALKING ACCESS
# ------------------------------------------

print("\nCOOLING CENTER ACCESSIBILITY SUMMARY")
print("-------------------------------------")

for threshold in WALKING_THRESHOLDS_MIN:

    covered = sum(
        row["walking_minutes"] <= threshold
        for row in results
    )

    percentage = (
        100 * covered / len(results)
        if results else 0
    )

    print(
        f"Within {threshold} minutes: "
        f"{covered} nodes ({percentage:.1f}%)"
    )

print("\nTotal analyzed vertices:", len(results))

print("\nCreated:")
print(output_file)
