from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.core.errors import ApiError
from app.db.session import get_db
from app.models import Bus, Trip, User
from app.models.enums import Role
from app.realtime.socket import emit_bus_location, emit_trip_status
from app.schemas.driver import DriverBusOut, LocationAck, LocationIn, TripOut, TripStartIn
from app.services import location_service, trip_service
from app.services.notification_service import check_and_notify

router = APIRouter(prefix="/driver", tags=["driver"])
driver = Depends(require_role(Role.driver))


@router.get("/buses", response_model=list[DriverBusOut])
def list_buses(user: User = driver, db: Session = Depends(get_db)):
    """Driver picks a bus. Buses with an active trip are 'in_use'."""
    return trip_service.list_buses_for_driver(db)


@router.get("/trip/active", response_model=TripOut | None)
def active_trip(user: User = driver, db: Session = Depends(get_db)):
    """Resume after a refresh. Returns null if there is no open trip."""
    trip = trip_service.get_active_trip_for_driver(db, user)
    return trip_service.trip_to_out(db, trip) if trip else None


@router.post("/trips", response_model=TripOut, status_code=201)
async def start_trip(body: TripStartIn, user: User = driver, db: Session = Depends(get_db)):
    """Start Trip. 409 if the bus is already in use. Then emit trip:status 'started'."""
    trip = trip_service.start_trip(db, user, body.bus_id)
    await emit_trip_status(trip.bus_id, "started")
    return trip_service.trip_to_out(db, trip)


@router.post("/trips/{trip_id}/end", response_model=TripOut)
async def end_trip(trip_id: int, user: User = driver, db: Session = Depends(get_db)):
    """End Trip. Then emit trip:status 'ended'."""
    trip = trip_service.end_trip(db, user, trip_id)
    await emit_trip_status(trip.bus_id, "ended")
    return trip_service.trip_to_out(db, trip)


@router.post("/location", response_model=LocationAck)
async def send_location(body: LocationIn, user: User = driver, db: Session = Depends(get_db)):
    """Flow: check trip is the driver's and active -> validate_location -> save_location ->
    emit_bus_location -> check_and_notify. Low accuracy or future timestamps are rejected, not stored.
    A rejected update is a normal 200 with accepted=false and a reason, so the app can show 'waiting for signal'."""
    trip = db.get(Trip, body.trip_id)
    if trip is None or trip.driver_id != user.id:
        raise ApiError(404, "NOT_FOUND", "That trip does not exist.")
    if trip.ended_at is not None:
        raise ApiError(409, "TRIP_ENDED", "This trip has ended.")
    reason = location_service.validate_location(body)
    if reason:
        return LocationAck(accepted=False, reason=reason)
    bus = db.get(Bus, trip.bus_id)
    location_service.save_location(db, trip, bus, body)
    await emit_bus_location(location_service.bus_to_out(db, bus))
    await check_and_notify(db, bus, trip)
    return LocationAck(accepted=True)