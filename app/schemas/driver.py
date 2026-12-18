from datetime import datetime
from typing import Literal

from pydantic import Field

from app.schemas.common import CamelModel


class DriverBusOut(CamelModel):
    id: int
    number: str
    plate: str
    route_name: str | None
    status: Literal["available", "in_use"]


class TripStartIn(CamelModel):
    bus_id: int


class TripOut(CamelModel):
    id: int
    bus_id: int
    bus_number: str
    route_name: str | None
    started_at: datetime
    ended_at: datetime | None = None


class LocationIn(CamelModel):
    trip_id: int
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    accuracy: float = Field(ge=0)  # metres
    timestamp: datetime  # device time, ISO 8601 UTC


class LocationAck(CamelModel):
    accepted: bool
    reason: str | None = None  # e.g. "LOW_ACCURACY", "FUTURE_TIMESTAMP"
