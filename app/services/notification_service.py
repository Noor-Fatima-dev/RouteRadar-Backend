from sqlalchemy.orm import Session

from app.models import Bus, Trip


def find_subscriptions_to_notify(db: Session, bus: Bus, trip: Trip) -> list:
    """Subscriptions for this bus's route where the bus is within APPROACH_RADIUS_M of the stop,
    and last_notified_trip_id != trip.id. Never notify from stale data."""
    pass


def mark_notified(db: Session, subscription, trip: Trip) -> None:
    """Set last_notified_trip_id so the student is alerted once per trip."""
    pass


async def check_and_notify(db: Session, bus: Bus, trip: Trip) -> None:
    """Call after every accepted location. Emit 'bus:approaching' to each matching student (realtime/socket.py)."""
    pass
