from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import FeedbackKind

now = lambda: datetime.now(timezone.utc)


class Stop(Base):
    __tablename__ = "stops"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    lat: Mapped[float] = mapped_column(Float)
    lng: Mapped[float] = mapped_column(Float)


class Route(Base):
    __tablename__ = "routes"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    route_stops: Mapped[list["RouteStop"]] = relationship(order_by="RouteStop.position", cascade="all, delete-orphan")


class RouteStop(Base):
    """Ordered stops of a route. position starts at 1. A stop appears once per route."""
    __tablename__ = "route_stops"
    route_id: Mapped[int] = mapped_column(ForeignKey("routes.id", ondelete="CASCADE"), primary_key=True)
    stop_id: Mapped[int] = mapped_column(ForeignKey("stops.id"), primary_key=True)
    position: Mapped[int] = mapped_column(Integer)
    stop: Mapped[Stop] = relationship()
    __table_args__ = (UniqueConstraint("route_id", "position"),)


class Bus(Base):
    """Holds its latest known location too (updated on every accepted driver update)."""
    __tablename__ = "buses"
    id: Mapped[int] = mapped_column(primary_key=True)
    number: Mapped[str] = mapped_column(String(20), unique=True)
    plate: Mapped[str] = mapped_column(String(20), unique=True)
    route_id: Mapped[int | None] = mapped_column(ForeignKey("routes.id"), nullable=True)
    last_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    last_lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    last_accuracy: Mapped[float | None] = mapped_column(Float, nullable=True)
    last_location_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    route: Mapped[Route | None] = relationship()


class Trip(Base):
    __tablename__ = "trips"
    id: Mapped[int] = mapped_column(primary_key=True)
    bus_id: Mapped[int] = mapped_column(ForeignKey("buses.id"))
    driver_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


# Business rule: one active trip per bus and per driver (partial unique indexes)
Index("one_active_trip_per_bus", Trip.bus_id, unique=True, postgresql_where=Trip.ended_at.is_(None), sqlite_where=Trip.ended_at.is_(None))
Index("one_active_trip_per_driver", Trip.driver_id, unique=True, postgresql_where=Trip.ended_at.is_(None), sqlite_where=Trip.ended_at.is_(None))


class LocationUpdate(Base):
    """History. Delete old rows with tasks/cleanup.py (HISTORY_RETENTION_DAYS)."""
    __tablename__ = "location_updates"
    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"), index=True)
    bus_id: Mapped[int] = mapped_column(ForeignKey("buses.id"))
    lat: Mapped[float] = mapped_column(Float)
    lng: Mapped[float] = mapped_column(Float)
    accuracy: Mapped[float] = mapped_column(Float)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class NotificationSubscription(Base):
    """last_notified_trip_id enforces: one alert per student per trip."""
    __tablename__ = "notification_subscriptions"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    route_id: Mapped[int] = mapped_column(ForeignKey("routes.id"))
    stop_id: Mapped[int] = mapped_column(ForeignKey("stops.id"))
    last_notified_trip_id: Mapped[int | None] = mapped_column(ForeignKey("trips.id"), nullable=True)
    __table_args__ = (UniqueConstraint("user_id", "stop_id"),)


class Feedback(Base):
    __tablename__ = "feedback"
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    bus_id: Mapped[int] = mapped_column(ForeignKey("buses.id"))
    driver_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    kind: Mapped[FeedbackKind] = mapped_column(Enum(FeedbackKind))
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)
