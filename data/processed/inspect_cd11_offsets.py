from osgeo import ogr
import math

ogr.UseExceptions()

points_ds = ogr.Open("data/processed/cooling_centers_cd11.gpkg")
network_ds = ogr.Open("data/processed/east_harlem_pedestrian_network.gpkg")

points = points_ds.GetLayer(0)
network = network_ds.GetLayer(0)

segments = []

for feature in network:
    segments.append({
        "id": feature.GetField("SegmentID"),
        "street": feature.GetField("Street"),
        "geometry": feature.GetGeometryRef().Clone()
    })


def closest_point_on_line(point, geometry):
    px, py = point.GetX(), point.GetY()
    best_distance_sq = float("inf")
    best_xy = None

    if geometry.GetGeometryCount() > 0:
        parts = [
            geometry.GetGeometryRef(i)
            for i in range(geometry.GetGeometryCount())
        ]
    else:
        parts = [geometry]

    for part in parts:
        for i in range(part.GetPointCount() - 1):
            x1, y1, *_ = part.GetPoint(i)
            x2, y2, *_ = part.GetPoint(i + 1)

            vx, vy = x2 - x1, y2 - y1
            length_sq = vx * vx + vy * vy

            if length_sq == 0:
                t = 0
            else:
                t = ((px - x1) * vx + (py - y1) * vy) / length_sq
                t = max(0, min(1, t))

            nx = x1 + t * vx
            ny = y1 + t * vy
            distance_sq = (nx - px) ** 2 + (ny - py) ** 2

            if distance_sq < best_distance_sq:
                best_distance_sq = distance_sq
                best_xy = (nx, ny)

    return best_xy


print("Facility point to nearest network geometry")
print("-" * 105)

for facility in points:
    point = facility.GetGeometryRef()
    px, py = point.GetX(), point.GetY()

    nearest = min(
        segments,
        key=lambda s: point.Distance(s["geometry"])
    )

    nx, ny = closest_point_on_line(point, nearest["geometry"])

    dx = nx - px
    dy = ny - py
    distance = math.hypot(dx, dy)
    bearing = math.degrees(math.atan2(dx, dy)) % 360

    print(
        f'{facility.GetField("facility_id"):>2} | '
        f'{facility.GetField("facility_name")} | ' 
        f'd={distance:6.2f} ft | '
        f'dX={dx:7.2f} | dY={dy:7.2f} | '
        f'bearing={bearing:6.1f} deg | '
        f'{nearest["street"]}'
    )
