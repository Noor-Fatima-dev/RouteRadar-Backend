from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.db.session import get_db
from app.models import Bus, Route, Stop, User
from app.models.enums import FeedbackKind, Role
from app.schemas.admin import (
    AdminBusOut, BusCreate, BusUpdate, OverviewOut, RouteCreate, RouteUpdate, StopCreate, StopUpdate, UserCreate, UserUpdate,
)
from app.schemas.auth import UserOut
from app.schemas.transport import FeedbackPage, RouteOut, StopOut
from app.services import admin_service, route_service, user_service
from app.services.admin_service import get_or_404

admin_only = require_role(Role.admin)
router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(admin_only)])


# ----- live overview -----
@router.get("/overview", response_model=OverviewOut)
def overview(db: Session = Depends(get_db)):
    """Counts (active, stale, no location, total) and every bus with its live/stale/none status."""
    return admin_service.overview(db)


# ----- users -----
@router.get("/users", response_model=list[UserOut])
def list_users(role: Role | None = None, q: str | None = None, db: Session = Depends(get_db)):
    return user_service.list_users(db, role, q)


@router.post("/users", response_model=UserOut, status_code=201)
def create_user(body: UserCreate, db: Session = Depends(get_db)):
    return user_service.create_user(db, body.name, body.email, body.password, body.role)


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(user_id: int, body: UserUpdate, me: User = Depends(admin_only), db: Session = Depends(get_db)):
    return user_service.update_user(db, get_or_404(db, User, user_id, "user"), body, me)


@router.delete("/users/{user_id}", status_code=204)
def delete_user(user_id: int, me: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Refuse to delete yourself or a driver with an active trip."""
    user_service.delete_user(db, get_or_404(db, User, user_id, "user"), me)


# ----- buses -----
@router.get("/buses", response_model=list[AdminBusOut])
def list_buses(db: Session = Depends(get_db)):
    return admin_service.list_buses(db)


@router.post("/buses", response_model=AdminBusOut, status_code=201)
def create_bus(body: BusCreate, db: Session = Depends(get_db)):
    """409 on a duplicate number or plate."""
    return admin_service.create_bus(db, body)


@router.patch("/buses/{bus_id}", response_model=AdminBusOut)
def update_bus(bus_id: int, body: BusUpdate, db: Session = Depends(get_db)):
    return admin_service.update_bus(db, get_or_404(db, Bus, bus_id, "bus"), body)


@router.delete("/buses/{bus_id}", status_code=204)
def delete_bus(bus_id: int, db: Session = Depends(get_db)):
    """409 if the bus has an active trip."""
    admin_service.delete_bus(db, get_or_404(db, Bus, bus_id, "bus"))


# ----- stops -----
@router.get("/stops", response_model=list[StopOut])
def list_stops(db: Session = Depends(get_db)):
    return db.scalars(select(Stop).order_by(Stop.name)).all()


@router.post("/stops", response_model=StopOut, status_code=201)
def create_stop(body: StopCreate, db: Session = Depends(get_db)):
    return admin_service.create_stop(db, body)


@router.patch("/stops/{stop_id}", response_model=StopOut)
def update_stop(stop_id: int, body: StopUpdate, db: Session = Depends(get_db)):
    return admin_service.update_stop(db, get_or_404(db, Stop, stop_id, "stop"), body)


@router.delete("/stops/{stop_id}", status_code=204)
def delete_stop(stop_id: int, db: Session = Depends(get_db)):
    """409 if a route uses this stop."""
    admin_service.delete_stop(db, get_or_404(db, Stop, stop_id, "stop"))


# ----- routes -----
@router.get("/routes", response_model=list[RouteOut])
def list_routes(db: Session = Depends(get_db)):
    routes = db.scalars(select(Route).options(route_service.with_stops()).order_by(Route.name)).all()
    return [route_service.route_to_out(r) for r in routes]


@router.post("/routes", response_model=RouteOut, status_code=201)
def create_route(body: RouteCreate, db: Session = Depends(get_db)):
    return route_service.route_to_out(route_service.create_route(db, body))


@router.patch("/routes/{route_id}", response_model=RouteOut)
def update_route(route_id: int, body: RouteUpdate, db: Session = Depends(get_db)):
    route = get_or_404(db, Route, route_id, "route")
    return route_service.route_to_out(route_service.update_route(db, route, body))


@router.delete("/routes/{route_id}", status_code=204)
def delete_route(route_id: int, db: Session = Depends(get_db)):
    """409 if a bus is assigned to it."""
    route_service.delete_route(db, get_or_404(db, Route, route_id, "route"))


# ----- feedback (read-only) -----
@router.get("/feedback", response_model=FeedbackPage)
def list_feedback(
    kind: FeedbackKind | None = None,
    driver_id: int | None = Query(default=None, alias="driverId"),
    bus_id: int | None = Query(default=None, alias="busId"),
    q: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=8, alias="pageSize", ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Newest first. Returns {items, total, page, pageSize} so the UI can paginate. Admins only: private data."""
    return admin_service.list_feedback(db, kind, driver_id, bus_id, q, page, page_size)