from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.db.session import get_db
from app.models.enums import Role
from app.schemas.admin import (
    AdminBusOut, BusCreate, BusUpdate, OverviewOut, RouteCreate, RouteUpdate, StopCreate, StopUpdate, UserCreate, UserUpdate,
)
from app.schemas.auth import UserOut
from app.schemas.transport import FeedbackPage, RouteOut, StopOut

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_role(Role.admin))])


# ----- live overview -----
@router.get("/overview", response_model=OverviewOut)
def overview(db: Session = Depends(get_db)):
    """Counts (active, stale, no location, total) and every bus with its live/stale/none status."""
    pass


# ----- users -----
@router.get("/users", response_model=list[UserOut])
def list_users(role: Role | None = None, q: str | None = None, db: Session = Depends(get_db)):
    pass


@router.post("/users", response_model=UserOut, status_code=201)
def create_user(body: UserCreate, db: Session = Depends(get_db)):
    pass


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(user_id: int, body: UserUpdate, db: Session = Depends(get_db)):
    pass


@router.delete("/users/{user_id}", status_code=204)
def delete_user(user_id: int, db: Session = Depends(get_db)):
    """Refuse to delete yourself or a driver with an active trip."""
    pass


# ----- buses -----
@router.get("/buses", response_model=list[AdminBusOut])
def list_buses(db: Session = Depends(get_db)):
    pass


@router.post("/buses", response_model=AdminBusOut, status_code=201)
def create_bus(body: BusCreate, db: Session = Depends(get_db)):
    """409 on a duplicate number or plate."""
    pass


@router.patch("/buses/{bus_id}", response_model=AdminBusOut)
def update_bus(bus_id: int, body: BusUpdate, db: Session = Depends(get_db)):
    pass


@router.delete("/buses/{bus_id}", status_code=204)
def delete_bus(bus_id: int, db: Session = Depends(get_db)):
    """409 if the bus has an active trip."""
    pass


# ----- stops -----
@router.get("/stops", response_model=list[StopOut])
def list_stops(db: Session = Depends(get_db)):
    pass


@router.post("/stops", response_model=StopOut, status_code=201)
def create_stop(body: StopCreate, db: Session = Depends(get_db)):
    pass


@router.patch("/stops/{stop_id}", response_model=StopOut)
def update_stop(stop_id: int, body: StopUpdate, db: Session = Depends(get_db)):
    pass


@router.delete("/stops/{stop_id}", status_code=204)
def delete_stop(stop_id: int, db: Session = Depends(get_db)):
    """409 if a route uses this stop."""
    pass


# ----- routes -----
@router.get("/routes", response_model=list[RouteOut])
def list_routes(db: Session = Depends(get_db)):
    pass


@router.post("/routes", response_model=RouteOut, status_code=201)
def create_route(body: RouteCreate, db: Session = Depends(get_db)):
    pass


@router.patch("/routes/{route_id}", response_model=RouteOut)
def update_route(route_id: int, body: RouteUpdate, db: Session = Depends(get_db)):
    pass


@router.delete("/routes/{route_id}", status_code=204)
def delete_route(route_id: int, db: Session = Depends(get_db)):
    """409 if a bus is assigned to it."""
    pass


# ----- feedback (read-only) -----
@router.get("/feedback", response_model=FeedbackPage)
def list_feedback(
    kind: str | None = None,
    driver_id: int | None = Query(default=None, alias="driverId"),
    bus_id: int | None = Query(default=None, alias="busId"),
    q: str | None = None,
    page: int = 1,
    page_size: int = Query(default=8, alias="pageSize"),
    db: Session = Depends(get_db),
):
    """Newest first. Admins only: this is private student data. Returns {items, total, page, pageSize}."""
    pass
