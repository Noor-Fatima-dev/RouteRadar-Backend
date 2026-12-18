import math
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Bus, LocationUpdate, Route
from app.schemas.transport import EtaOut
from app.services import geo_service, route_service, trip_service

DEFAULT_SPEED_KMH = 25  # used when there is not enough movement data yet
MIN_SPEED_KMH = 8  # a bus stuck at a light must not promise an ETA of hours
MAX_SPEED_KMH = 60  # GPS jumps must not promise an ETA of seconds
MIN_WINDOW_S = 15  # need at least this much time between fixes to trust a speed
TRAIL_SIZE = 6  # recent location updates used (about 30 s at one update per 5 s)
BACKTRACK_M = 150  # GPS noise allowance when snapping to the route
PASSED_TOLERANCE_M = 50  # a stop less than this behind the bus still counts as "here"
ARRIVING_M = 50  # closer than this to a stop = 0 minutes
OFF_ROUTE_M = 1500  # further than this from the route line: we can't trust an ETA


def average_speed_kmh(alongs_m: list[float], times: list[datetime]) -> float:
    """Speed along the route between the oldest and newest fix. Falls back to a default when there is too little
    data, and is clamped to a sensible range."""
    if len(alongs_m) < 2 or len(times) < 2:
        return DEFAULT_SPEED_KMH
    seconds = (times[-1] - times[0]).total_seconds()
    if seconds < MIN_WINDOW_S:
        return DEFAULT_SPEED_KMH
    kmh = max(alongs_m[-1] - alongs_m[0], 0) / seconds * 3.6
    return min(max(kmh, MIN_SPEED_KMH), MAX_SPEED_KMH)


def compute_etas(db: Session, bus: Bus) -> list[EtaOut]:
    """ETA per upcoming stop = remaining distance along the route / recent average speed. Computed on the server only.
    Stops the bus already passed are left out. Return [] if the bus is not on a trip, has no route or location,
    or is too far from its route."""
    if bus.route_id is None or bus.last_lat is None or bus.last_lng is None:
        return []
    trip = trip_service.active_trip_for_bus(db, bus.id)
    if trip is None:
        return []
    route = db.scalar(select(Route).where(Route.id == bus.route_id).options(route_service.with_stops()))
    stops = route.route_stops if route else []
    if len(stops) < 2:
        return []
    points = [(rs.stop.lat, rs.stop.lng) for rs in stops]
    stop_cum = geo_service.route_cumulative_m(points)  # the stops are the route's corner points

    recent = db.scalars(
        select(LocationUpdate).where(LocationUpdate.trip_id == trip.id).order_by(LocationUpdate.id.desc()).limit(TRAIL_SIZE)
    ).all()[::-1]  # oldest first
    fixes = [(u.lat, u.lng, u.recorded_at) for u in recent] or [(bus.last_lat, bus.last_lng, None)]

    alongs, previous, off_route = [], None, 0.0
    for lat, lng, _ in fixes:  # snap each fix, never letting the position jump backwards along the route
        along, off_route = geo_service.project_on_route(points, lat, lng, None if previous is None else previous - BACKTRACK_M)
        alongs.append(along)
        previous = along
    if off_route > OFF_ROUTE_M:
        return []

    speed = average_speed_kmh(alongs, [t for _, _, t in fixes]) if recent else DEFAULT_SPEED_KMH
    current = alongs[-1]
    etas = []
    for rs, cum in zip(stops, stop_cum):
        remaining = cum - current
        if remaining < -PASSED_TOLERANCE_M:
            continue  # the bus has already gone past this stop
        remaining = max(remaining, 0.0)
        minutes = 0 if remaining <= ARRIVING_M else math.ceil(remaining / 1000 / speed * 60)
        etas.append(EtaOut(stop_id=rs.stop_id, minutes=minutes, distance_km=round(remaining / 1000, 2)))
    return etas