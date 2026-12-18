from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.models import Bus, Route, Trip, User
from app.schemas.driver import DriverBusOut, TripOut


def active_trip_for_bus(db: Session, bus_id: int) -> Trip | None:
    """The bus's open trip (ended_at is null), or None."""
    return db.scalar(select(Trip).where(Trip.bus_id == bus_id, Trip.ended_at.is_(None)))


def trip_to_out(db: Session, trip: Trip) -> TripOut:
    bus = db.get(Bus, trip.bus_id)
    route = db.get(Route, bus.route_id) if bus.route_id else None
    return TripOut(
        id=trip.id, bus_id=bus.id, bus_number=bus.number, route_name=route.name if route else None,
        started_at=trip.started_at, ended_at=trip.ended_at,
    )


def list_buses_for_driver(db: Session) -> list[DriverBusOut]:
    """Buses a driver can pick: 'available', or 'in_use' if it has an active trip.
    Buses with no route are left out: they can't run a trip."""
    buses = db.scalars(select(Bus).where(Bus.route_id.is_not(None)).order_by(Bus.number)).all()
    busy = set(db.scalars(select(Trip.bus_id).where(Trip.ended_at.is_(None))).all())
    route_names = dict(db.execute(select(Route.id, Route.name)).all())
    return [
        DriverBusOut(
            id=b.id, number=b.number, plate=b.plate, route_name=route_names.get(b.route_id),
            status="in_use" if b.id in busy else "available",
        )
        for b in buses
    ]


def get_active_trip_for_driver(db: Session, driver: User) -> Trip | None:
    """The driver's open trip (ended_at is null). Used to resume after a page refresh."""
    return db.scalar(select(Trip).where(Trip.driver_id == driver.id, Trip.ended_at.is_(None)))


def start_trip(db: Session, driver: User, bus_id: int) -> Trip:
    """Rule: one active trip per bus. If the bus or the driver already has one, raise ApiError(409)."""
    bus = db.get(Bus, bus_id)
    if bus is None:
        raise ApiError(404, "NOT_FOUND", "That bus does not exist.")
    if bus.route_id is None:
        raise ApiError(409, "NO_ROUTE", "This bus has no route yet. Ask the admin to assign one.")
    if get_active_trip_for_driver(db, driver):
        raise ApiError(409, "DRIVER_BUSY", "You already have a trip running. End it first.")
    if active_trip_for_bus(db, bus.id):
        raise ApiError(409, "BUS_IN_USE", "Another driver is already on this bus.")
    trip = Trip(bus_id=bus.id, driver_id=driver.id)
    db.add(trip)
    try:
        db.commit()
    except IntegrityError:  # two drivers tapped Start on the same bus at once (partial unique index)
        db.rollback()
        raise ApiError(409, "BUS_IN_USE", "Another driver is already on this bus.")
    db.refresh(trip)
    return trip


def end_trip(db: Session, driver: User, trip_id: int) -> Trip:
    """Set ended_at. Only the trip's own driver may end it. Students must stop seeing the bus as live right away."""
    trip = db.get(Trip, trip_id)
    if trip is None or trip.driver_id != driver.id:
        raise ApiError(404, "NOT_FOUND", "That trip does not exist.")  # same answer for "not yours": no leaking
    if trip.ended_at is None:  # ending twice (a retried tap) just returns the finished trip
        trip.ended_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(trip)
    return trip