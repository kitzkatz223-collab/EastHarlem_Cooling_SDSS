import sqlite3
from collections import defaultdict, Counter

db = "data/processed/east_harlem_pedestrian_network.gpkg"
con = sqlite3.connect(db)

rows = con.execute("""
    SELECT SegmentID, Street, NodeIDFrom, NodeIDTo,
           SHAPE_Length, network_scope
    FROM pedestrian_network
""").fetchall()

parent = {}

def find(x):
    parent.setdefault(x, x)
    if parent[x] != x:
        parent[x] = find(parent[x])
    return parent[x]

def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra

for r in rows:
    _, _, nfrom, nto, _, _ = r
    if nfrom and nto:
        union(nfrom, nto)

components = defaultdict(list)

for r in rows:
    sid, street, nfrom, nto, length, scope = r
    root = find(nfrom) if nfrom else "MISSING"
    components[root].append(r)

ordered = sorted(components.values(), key=len, reverse=True)

with open("data/processed/network_components.csv", "w") as f:
    f.write("component_id,segment_count,length_miles,core_segments,boundary_connectors\n")
    for i, comp in enumerate(ordered, 1):
        miles = sum(r[4] for r in comp) / 5280
        core = sum(r[5] == "CD11_CORE" for r in comp)
        boundary = sum(r[5] == "BOUNDARY_CONNECTOR" for r in comp)
        f.write(f"{i},{len(comp)},{miles:.4f},{core},{boundary}\n")

with open("data/processed/disconnected_segments.csv", "w") as f:
    f.write("component_id,SegmentID,Street,NodeIDFrom,NodeIDTo,length_ft,network_scope\n")
    for i, comp in enumerate(ordered, 1):
        if i == 1:
            continue
        for r in comp:
            f.write(f"{i},{r[0]},{r[1]},{r[2]},{r[3]},{r[4]:.1f},{r[5]}\n")

print("Connected components:", len(ordered))
print("Component summary:")
for i, comp in enumerate(ordered, 1):
    miles = sum(r[4] for r in comp) / 5280
    print(f"  {i}: {len(comp)} segments, {miles:.4f} miles")

print("\nDisconnected segments written to disconnected_segments.csv")
con.close()
