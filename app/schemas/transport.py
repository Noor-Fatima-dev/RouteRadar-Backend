from datetime import datetime

from pydantic import Field

from app.models.enums import FeedbackKind
from app.schemas.common import CamelModel


class StopOut(CamelModel):
    id: int
    name: str
    lat: float
    lng: float


class RouteStopOut(StopOut):
    order: int


class RouteOut(CamelModel):
    id: int
    name: str
    stops: list[RouteStopOut] = []


class LocationOut(CamelModel):
    lat: float
    lng: float
    updated_at: datetime  # ISO 8601 UTC


class EtaOut(CamelModel):
    stop_id: int
    minutes: int
    distance_km: float


class BusOut(CamelModel):
    id: int
    number: str
    plate: str
    route_id: int | None
    location: LocationOut | None
    is_live: bool  # computed by the SERVER (location under LIVE_SECONDS old)
    trip_active: bool  # has an open trip. location + not trip_active = "trip ended"
    approaching: bool = False  # for the REQUESTING student: live bus near one of their subscribed stops
    etas: list[EtaOut] = []


class SubscriptionIn(CamelModel):
    stop_id: int
    route_id: int


class SubscriptionOut(CamelModel):
    id: int
    stop_id: int
    route_id: int


class FeedbackIn(CamelModel):
    bus_id: int
    kind: FeedbackKind
    rating: int | None = Field(default=None, ge=1, le=5)
    comment: str | None = Field(default=None, max_length=500)


class FeedbackOut(CamelModel):
    id: int
    kind: FeedbackKind
    rating: int | None
    comment: str | None
    created_at: datetime
    student_name: str
    bus_id: int
    bus_number: str
    driver_id: int | None
    driver_name: str | None
    
class FeedbackPage(CamelModel):
    items: list[FeedbackOut]
    total: int
    page: int
    page_size: int
