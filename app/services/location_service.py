from datetime import datetime

from sqlalchemy.orm import Session

from app.models import Bus, Trip
from app.schemas.driver import LocationIn


def is_live(updated_at: datetime | None) -> bool:
    """Live only if the location is under settings.LIVE_SECONDS old. Never trust the client for this."""
    pass


def validate_location(payload: LocationIn) -> str | None:
    """Return a reason string if rejected: LOW_ACCURACY (over MAX_ACCURACY_M) or FUTURE_TIMESTAMP. None if OK."""
    pass


def save_location(db: Session, trip: Trip, bus: Bus, payload: LocationIn) -> None:
    """Insert a location_updates row and update the bus's latest location and time."""
    pass


def bus_to_out(db: Session, bus: Bus, user=None):
    """Build a BusOut: location, is_live, trip_active (open trip exists), etas (see eta_service).
    If user is given, also set approaching (live + within APPROACH_RADIUS_M of one of their subscribed stops)."""
    pass
