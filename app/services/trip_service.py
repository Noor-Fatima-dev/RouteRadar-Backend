from sqlalchemy.orm import Session

from app.models import Bus, Trip, User


def list_buses_for_driver(db: Session) -> list[dict]:
    """All buses with status 'available' or 'in_use' (has an active trip)."""
    pass


def get_active_trip_for_driver(db: Session, driver: User) -> Trip | None:
    """The driver's open trip (ended_at is null). Used to resume after a page refresh."""
    pass


def start_trip(db: Session, driver: User, bus_id: int) -> Trip:
    """Rule: one active trip per bus. If the bus or the driver already has one, raise ApiError(409)."""
    pass


def end_trip(db: Session, driver: User, trip_id: int) -> Trip:
    """Set ended_at. Only the trip's own driver may end it. Students must stop seeing the bus as live right away."""
    pass
