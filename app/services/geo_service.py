import math

EARTH_RADIUS_M = 6_371_000

Point = tuple[float, float]  # (lat, lng)


def haversine_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Distance in metres between two points on the earth."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def route_cumulative_m(points: list[Point]) -> list[float]:
    """Distance along the route at each point: [0, d(p0->p1), d(p0->p2), ...]. The route is the straight
    lines between consecutive stops, so the more stops a route has, the closer this is to the real road."""
    cum = [0.0]
    for i in range(1, len(points)):
        cum.append(cum[-1] + haversine_m(*points[i - 1], *points[i]))
    return cum


def _xy(lat: float, lng: float, lat0: float, lng0: float) -> tuple[float, float]:
    """Flat-map metres of a point relative to an origin. Accurate enough over a few kilometres."""
    x = math.radians(lng - lng0) * math.cos(math.radians(lat0)) * EARTH_RADIUS_M
    y = math.radians(lat - lat0) * EARTH_RADIUS_M
    return x, y


def project_on_route(points: list[Point], lat: float, lng: float, min_along_m: float | None = None) -> tuple[float, float]:
    """Snap a GPS point onto the route. Returns (along_m, off_route_m):
    how far along the route the bus is, and how far it is from the route line.

    min_along_m stops the answer jumping BACKWARDS onto an earlier part of the road. This matters when a route
    passes the same area twice (out and back). Pass the previous position's 'along' minus a little slack."""
    cum = route_cumulative_m(points)
    candidates = []
    for i in range(len(points) - 1):
        (alat, alng), (blat, blng) = points[i], points[i + 1]
        bx, by = _xy(blat, blng, alat, alng)
        px, py = _xy(lat, lng, alat, alng)
        seg2 = bx * bx + by * by
        t = 0.0 if seg2 == 0 else max(0.0, min(1.0, (px * bx + py * by) / seg2))
        off = math.hypot(px - t * bx, py - t * by)
        candidates.append((off, cum[i] + t * (cum[i + 1] - cum[i])))
    allowed = [c for c in candidates if min_along_m is None or c[1] >= min_along_m] or candidates
    off, along = min(allowed)
    return along, off