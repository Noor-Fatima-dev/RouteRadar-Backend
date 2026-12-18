import re

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import ApiError
from app.models import Bus, NotificationSubscription, Route, RouteStop, Stop
from app.schemas.admin import RouteCreate, RouteUpdate
from app.schemas.transport import RouteOut, RouteStopOut
from app.services import trip_service


def with_stops():
    """Load a route's ordered stops in one go (avoids one query per route)."""
    return selectinload(Route.route_stops).selectinload(RouteStop.stop)


def route_to_out(route: Route) -> RouteOut:
    """Build RouteOut with ordered stops (order = position)."""
    stops = [
        RouteStopOut(id=rs.stop.id, name=rs.stop.name, lat=rs.stop.lat, lng=rs.stop.lng, order=rs.position)
        for rs in route.route_stops
    ]
    return RouteOut(id=route.id, name=route.name, stops=stops)


# ---------- helpers ----------
def _clean_name(name: str) -> str:
    name = re.sub(r"\s+", " ", name).strip()
    if not name:
        raise ApiError(422, "VALIDATION_ERROR", "name: cannot be empty")
    return name


def _name_taken(db: Session, name: str, exclude_id: int | None = None) -> bool:
    stmt = select(Route.id).where(func.lower(Route.name) == name.lower())
    if exclude_id is not None:
        stmt = stmt.where(Route.id != exclude_id)
    return db.scalar(stmt) is not None


def _check_stop_ids(db: Session, stop_ids: list[int]) -> None:
    if len(set(stop_ids)) != len(stop_ids):
        raise ApiError(422, "DUPLICATE_STOPS", "A stop can appear only once in a route.")
    found = set(db.scalars(select(Stop.id).where(Stop.id.in_(stop_ids))).all())
    for sid in stop_ids:
        if sid not in found:
            raise ApiError(422, "UNKNOWN_STOP", f"Stop {sid} does not exist.")


def _reload(db: Session, route_id: int) -> Route:
    stmt = select(Route).where(Route.id == route_id).options(with_stops()).execution_options(populate_existing=True)
    return db.scalar(stmt)


# ---------- admin ----------
def create_route(db: Session, data: RouteCreate) -> Route:
    """Validate: at least 2 stops, no repeats, all stop ids exist. Save RouteStop rows in the given order."""
    name = _clean_name(data.name)
    if _name_taken(db, name):
        raise ApiError(409, "DUPLICATE_NAME", "A route with this name already exists.")
    _check_stop_ids(db, data.stop_ids)
    route = Route(name=name)
    route.route_stops = [RouteStop(stop_id=sid, position=i) for i, sid in enumerate(data.stop_ids, start=1)]
    db.add(route)
    db.commit()
    return _reload(db, route.id)


def update_route(db: Session, route: Route, data: RouteUpdate) -> Route:
    """Rename and/or replace the ordered stops."""
    if data.name is not None:
        name = _clean_name(data.name)
        if _name_taken(db, name, exclude_id=route.id):
            raise ApiError(409, "DUPLICATE_NAME", "A route with this name already exists.")
        route.name = name
    if data.stop_ids is not None:
        _check_stop_ids(db, data.stop_ids)
        for bus in db.scalars(select(Bus).where(Bus.route_id == route.id)).all():
            if trip_service.active_trip_for_bus(db, bus.id):
                raise ApiError(409, "ROUTE_IN_USE", "A bus on this route has a trip running. Change the stops after it ends.")
        route.route_stops.clear()
        db.flush()  # remove the old rows before inserting the new order
        route.route_stops.extend(RouteStop(stop_id=sid, position=i) for i, sid in enumerate(data.stop_ids, start=1))
    db.commit()
    return _reload(db, route.id)


def delete_route(db: Session, route: Route) -> None:
    if db.scalar(select(Bus.id).where(Bus.route_id == route.id).limit(1)):
        raise ApiError(409, "BUS_ASSIGNED", "Buses are assigned to this route. Move them to another route first.")
    for sub in db.scalars(select(NotificationSubscription).where(NotificationSubscription.route_id == route.id)).all():
        db.delete(sub)
    db.delete(route)  # its route_stops go with it
    db.commit()


def suggest_routes_for_stop(db: Session, stop_id: int) -> list[Route]:
    """Routes that serve the stop (FR-07)."""
    query = (
        select(Route)
        .join(RouteStop, RouteStop.route_id == Route.id)
        .where(RouteStop.stop_id == stop_id)
        .options(with_stops())
        .order_by(Route.name)
    )
    return list(db.scalars(query).all())