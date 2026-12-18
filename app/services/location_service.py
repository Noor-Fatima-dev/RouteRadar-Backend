from datetime import datetime, timedelta, timezone

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Bus, LocationUpdate, Trip
from app.schemas.driver import LocationIn
from app.schemas.transport import BusOut, LocationOut
from app.services import eta_service

FUTURE_TOLERANCE_S = 10  # phone clocks drift a little; more than this ahead of the server is rejected


def _aware(dt: datetime) -> datetime:
    """SQLite hands back naive datetimes. Treat them as UTC."""
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def is_live(updated_at: datetime | None) -> bool:
    """Live only if the location is under settings.LIVE_SECONDS old. Never trust the client for this."""
    if updated_at is None:
        return False
    age = (datetime.now(timezone.utc) - _aware(updated_at)).total_seconds()
    return age < settings.LIVE_SECONDS


def validate_location(payload: LocationIn) -> str | None:
    """Return a reason string if rejected, None if OK.
    LOW_ACCURACY (over MAX_ACCURACY_M), FUTURE_TIMESTAMP, or STALE_TIMESTAMP (older than the live window:
    the phone's clock is wrong or the update was delayed, and old data must never look live)."""
    now = datetime.now(timezone.utc)
    stamp = _aware(payload.timestamp)
    if payload.accuracy > settings.MAX_ACCURACY_M:
        return "LOW_ACCURACY"
    if stamp > now + timedelta(seconds=FUTURE_TOLERANCE_S):
        return "FUTURE_TIMESTAMP"
    if now - stamp > timedelta(seconds=settings.LIVE_SECONDS):
        return "STALE_TIMESTAMP"
    return None


def save_location(db: Session, trip: Trip, bus: Bus, payload: LocationIn) -> None:
    """Insert a location_updates row and update the bus's latest location and time.
    The bus's 'updated at' is the SERVER's receive time, so a wrong phone clock can't fake freshness."""
    db.add(LocationUpdate(
        trip_id=trip.id, bus_id=bus.id, lat=payload.lat, lng=payload.lng, accuracy=payload.accuracy,
        recorded_at=_aware(payload.timestamp),
    ))
    bus.last_lat, bus.last_lng, bus.last_accuracy = payload.lat, payload.lng, payload.accuracy
    bus.last_location_at = datetime.now(timezone.utc)
    db.commit()


def bus_to_out(db: Session, bus: Bus, user=None) -> BusOut:
    """Build a BusOut: location, is_live, trip_active (open trip exists), etas (see eta_service).
    If user is given, also set approaching (live + within APPROACH_RADIUS_M of one of their subscribed stops)."""
    trip_active = bool(db.scalar(select(exists().where(Trip.bus_id == bus.id, Trip.ended_at.is_(None)))))
    has_location = bus.last_lat is not None and bus.last_lng is not None and bus.last_location_at is not None
    location = (
        LocationOut(lat=bus.last_lat, lng=bus.last_lng, updated_at=_aware(bus.last_location_at)) if has_location else None
    )
    # Live needs BOTH an open trip and a fresh update, so ending a trip makes the bus not-live straight away
    live = trip_active and is_live(bus.last_location_at)
    return BusOut(
        id=bus.id, number=bus.number, plate=bus.plate, route_id=bus.route_id,
        location=location, is_live=live, trip_active=trip_active,
        approaching=False,  # TODO(step 6): needs subscriptions and geo math
        etas=eta_service.compute_etas(db, bus) if live else [],
    )