from pydantic import EmailStr, Field

from app.models.enums import Role
from app.schemas.common import CamelModel
from app.schemas.transport import RouteOut


class UserCreate(CamelModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    role: Role
    password: str = Field(min_length=8, max_length=128)


class UserUpdate(CamelModel):
    name: str | None = None
    email: EmailStr | None = None
    role: Role | None = None
    password: str | None = Field(default=None, min_length=8)
    is_active: bool | None = None


class BusCreate(CamelModel):
    number: str
    plate: str
    route_id: int | None = None


class BusUpdate(CamelModel):
    number: str | None = None
    plate: str | None = None
    route_id: int | None = None

class AdminBusOut(CamelModel):
    id: int
    number: str
    plate: str
    route_id: int | None
    route_name: str | None
    driver_name: str | None  # driver of the active trip, if any
    trip_active: bool

class StopCreate(CamelModel):
    name: str
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class StopUpdate(CamelModel):
    name: str | None = None
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)


class RouteCreate(CamelModel):
    name: str
    stop_ids: list[int] = Field(min_length=2)  # ordered, no repeats


class RouteUpdate(CamelModel):
    name: str | None = None
    stop_ids: list[int] | None = Field(default=None, min_length=2)


class OverviewBus(CamelModel):
    id: int
    number: str
    plate: str
    route_name: str | None
    driver_name: str | None
    lat: float | None
    lng: float | None
    updated_at: str | None
    status: str  # "live" | "stale" | "none"


class OverviewOut(CamelModel):
    active: int
    stale: int
    no_location: int
    total: int
    buses: list[OverviewBus]
