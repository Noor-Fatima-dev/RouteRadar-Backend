from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.errors import ApiError
from app.db.session import get_db
from app.models import Bus, Route, Stop, User
from app.schemas.transport import BusOut, RouteOut, StopOut
from app.services import route_service
from app.services.location_service import bus_to_out

router = APIRouter(tags=["catalog"], dependencies=[Depends(get_current_user)])


@router.get("/routes", response_model=list[RouteOut])
def list_routes(db: Session = Depends(get_db)):
    routes = db.scalars(select(Route).options(route_service.with_stops()).order_by(Route.name)).all()
    return [route_service.route_to_out(r) for r in routes]


# IMPORTANT: keep /routes/suggest ABOVE /routes/{route_id}, or "suggest" is read as an id.
@router.get("/routes/suggest", response_model=list[RouteOut])
def suggest_routes(stop_id: int = Query(alias="stopId"), db: Session = Depends(get_db)):
    """FR-07: routes serving a stop."""
    if db.get(Stop, stop_id) is None:
        raise ApiError(404, "NOT_FOUND", "That stop does not exist.")
    return [route_service.route_to_out(r) for r in route_service.suggest_routes_for_stop(db, stop_id)]


@router.get("/routes/{route_id}", response_model=RouteOut)
def get_route(route_id: int, db: Session = Depends(get_db)):
    route = db.scalar(select(Route).where(Route.id == route_id).options(route_service.with_stops()))
    if route is None:
        raise ApiError(404, "NOT_FOUND", "That route does not exist.")
    return route_service.route_to_out(route)


@router.get("/stops", response_model=list[StopOut])
def list_stops(db: Session = Depends(get_db)):
    return db.scalars(select(Stop).order_by(Stop.name)).all()


@router.get("/buses", response_model=list[BusOut])
def list_buses(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Each bus with location, isLive, tripActive and etas."""
    return [bus_to_out(db, b, user) for b in db.scalars(select(Bus).order_by(Bus.number)).all()]


@router.get("/buses/{bus_id}", response_model=BusOut)
def get_bus(bus_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Also sets approaching=True if the bus is live and near a stop this student subscribed to.
    The app polls this as a fallback when the socket drops, so alerts are not lost."""
    bus = db.get(Bus, bus_id)
    if bus is None:
        raise ApiError(404, "NOT_FOUND", "That bus does not exist.")
    return bus_to_out(db, bus, user)