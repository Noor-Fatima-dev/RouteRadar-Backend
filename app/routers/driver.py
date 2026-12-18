from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.db.session import get_db
from app.models import User
from app.models.enums import Role
from app.schemas.driver import DriverBusOut, LocationAck, LocationIn, TripOut, TripStartIn

router = APIRouter(prefix="/driver", tags=["driver"])
driver = Depends(require_role(Role.driver))


@router.get("/buses", response_model=list[DriverBusOut])
def list_buses(user: User = driver, db: Session = Depends(get_db)):
    """Driver picks a bus. Buses with an active trip are 'in_use'."""
    pass


@router.get("/trip/active", response_model=TripOut | None)
def active_trip(user: User = driver, db: Session = Depends(get_db)):
    """Resume after a refresh. Returns null if there is no open trip."""
    pass


@router.post("/trips", response_model=TripOut, status_code=201)
async def start_trip(body: TripStartIn, user: User = driver, db: Session = Depends(get_db)):
    """Start Trip. 409 if the bus is already in use. Then emit trip:status 'started'."""
    pass


@router.post("/trips/{trip_id}/end", response_model=TripOut)
async def end_trip(trip_id: int, user: User = driver, db: Session = Depends(get_db)):
    """End Trip. Then emit trip:status 'ended'."""
    pass


@router.post("/location", response_model=LocationAck)
async def send_location(body: LocationIn, user: User = driver, db: Session = Depends(get_db)):
    """Flow: check trip is the driver's and active -> validate_location -> save_location ->
    emit_bus_location -> check_and_notify. Low accuracy or future timestamps are rejected, not stored."""
    pass
