import re

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, aliased

from app.core.errors import ApiError
from app.models import Bus, Feedback, NotificationSubscription, Route, RouteStop, Stop, Trip, User
from app.schemas.admin import AdminBusOut, BusCreate, BusUpdate, OverviewBus, OverviewOut, StopCreate, StopUpdate
from app.schemas.transport import FeedbackOut, FeedbackPage
from app.services import trip_service
from app.services.location_service import _aware, is_live


def get_or_404(db: Session, model, obj_id: int, label: str):
    obj = db.get(model, obj_id)
    if obj is None:
        raise ApiError(404, "NOT_FOUND", f"That {label} does not exist.")
    return obj


def _clean(text: str, field: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        raise ApiError(422, "VALIDATION_ERROR", f"{field}: cannot be empty")
    return text


# ---------- buses ----------
def bus_admin_out(db: Session, bus: Bus) -> AdminBusOut:
    trip = trip_service.active_trip_for_bus(db, bus.id)
    driver = db.get(User, trip.driver_id) if trip else None
    route = db.get(Route, bus.route_id) if bus.route_id else None
    return AdminBusOut(
        id=bus.id, number=bus.number, plate=bus.plate, route_id=bus.route_id,
        route_name=route.name if route else None, driver_name=driver.name if driver else None,
        trip_active=trip is not None,
    )


def list_buses(db: Session) -> list[AdminBusOut]:
    return [bus_admin_out(db, b) for b in db.scalars(select(Bus).order_by(Bus.number)).all()]


def _bus_clash(db: Session, number: str, plate: str, exclude_id: int | None = None) -> None:
    for column, value, label in ((Bus.number, number, "number"), (Bus.plate, plate, "plate")):
        stmt = select(Bus.id).where(func.lower(column) == value.lower())
        if exclude_id is not None:
            stmt = stmt.where(Bus.id != exclude_id)
        if db.scalar(stmt):
            raise ApiError(409, "DUPLICATE_BUS", f"A bus with this {label} already exists.")


def create_bus(db: Session, data: BusCreate) -> AdminBusOut:
    number, plate = _clean(data.number, "number"), _clean(data.plate, "plate").upper()
    if data.route_id is not None:
        get_or_404(db, Route, data.route_id, "route")
    _bus_clash(db, number, plate)
    bus = Bus(number=number, plate=plate, route_id=data.route_id)
    db.add(bus)
    db.commit()
    return bus_admin_out(db, bus)


def update_bus(db: Session, bus: Bus, data: BusUpdate) -> AdminBusOut:
    number = _clean(data.number, "number") if data.number is not None else bus.number
    plate = _clean(data.plate, "plate").upper() if data.plate is not None else bus.plate
    _bus_clash(db, number, plate, exclude_id=bus.id)
    if "route_id" in data.model_fields_set:  # sending null means "no route"
        if data.route_id is not None:
            get_or_404(db, Route, data.route_id, "route")
        if data.route_id != bus.route_id and trip_service.active_trip_for_bus(db, bus.id):
            raise ApiError(409, "BUS_IN_USE", "This bus has a trip running. Change its route after the trip ends.")
        bus.route_id = data.route_id
    bus.number, bus.plate = number, plate
    db.commit()
    return bus_admin_out(db, bus)


def delete_bus(db: Session, bus: Bus) -> None:
    if trip_service.active_trip_for_bus(db, bus.id):
        raise ApiError(409, "BUS_IN_USE", "This bus has a trip running right now.")
    if db.scalar(select(Trip.id).where(Trip.bus_id == bus.id).limit(1)) or db.scalar(
        select(Feedback.id).where(Feedback.bus_id == bus.id).limit(1)
    ):
        raise ApiError(409, "HAS_HISTORY", "This bus has trips or feedback on record, so it can't be deleted.")
    db.delete(bus)
    db.commit()


# ---------- stops ----------
def _stop_name_taken(db: Session, name: str, exclude_id: int | None = None) -> bool:
    stmt = select(Stop.id).where(func.lower(Stop.name) == name.lower())
    if exclude_id is not None:
        stmt = stmt.where(Stop.id != exclude_id)
    return db.scalar(stmt) is not None


def create_stop(db: Session, data: StopCreate) -> Stop:
    name = _clean(data.name, "name")
    if _stop_name_taken(db, name):
        raise ApiError(409, "DUPLICATE_NAME", "A stop with this name already exists.")
    stop = Stop(name=name, lat=data.lat, lng=data.lng)
    db.add(stop)
    db.commit()
    db.refresh(stop)
    return stop


def update_stop(db: Session, stop: Stop, data: StopUpdate) -> Stop:
    if data.name is not None:
        name = _clean(data.name, "name")
        if _stop_name_taken(db, name, exclude_id=stop.id):
            raise ApiError(409, "DUPLICATE_NAME", "A stop with this name already exists.")
        stop.name = name
    if data.lat is not None:
        stop.lat = data.lat
    if data.lng is not None:
        stop.lng = data.lng
    db.commit()
    db.refresh(stop)
    return stop


def delete_stop(db: Session, stop: Stop) -> None:
    routes = db.scalars(select(Route.name).join(RouteStop).where(RouteStop.stop_id == stop.id)).all()
    if routes:
        raise ApiError(409, "STOP_IN_USE", f"This stop is used by: {', '.join(routes)}. Remove it from them first.")
    for sub in db.scalars(select(NotificationSubscription).where(NotificationSubscription.stop_id == stop.id)).all():
        db.delete(sub)
    db.delete(stop)
    db.commit()


# ---------- live overview ----------
def overview(db: Session) -> OverviewOut:
    """Status per bus: 'live' (trip running, fresh location), 'stale' (trip running, location older than the
    limit), 'none' (no trip running). Last known position is included whenever there is one."""
    rows, counts = [], {"live": 0, "stale": 0, "none": 0}
    for bus in db.scalars(select(Bus).order_by(Bus.number)).all():
        trip = trip_service.active_trip_for_bus(db, bus.id)
        if trip is None:
            status = "none"
        else:
            status = "live" if is_live(bus.last_location_at) else "stale"
        counts[status] += 1
        driver = db.get(User, trip.driver_id) if trip else None
        route = db.get(Route, bus.route_id) if bus.route_id else None
        rows.append(OverviewBus(
            id=bus.id, number=bus.number, plate=bus.plate, route_name=route.name if route else None,
            driver_name=driver.name if driver else None, lat=bus.last_lat, lng=bus.last_lng,
            updated_at=_aware(bus.last_location_at).isoformat() if bus.last_location_at else None, status=status,
        ))
    order = {"live": 0, "stale": 1, "none": 2}
    rows.sort(key=lambda b: order[b.status])
    return OverviewOut(active=counts["live"], stale=counts["stale"], no_location=counts["none"], total=len(rows), buses=rows)


# ---------- feedback (read-only) ----------
def list_feedback(db: Session, kind, driver_id: int | None, bus_id: int | None, q: str | None, page: int, page_size: int) -> FeedbackPage:
    student, driver = aliased(User), aliased(User)
    stmt = (
        select(Feedback, student.name, Bus.number, driver.name)
        .join(student, student.id == Feedback.student_id)
        .join(Bus, Bus.id == Feedback.bus_id)
        .outerjoin(driver, driver.id == Feedback.driver_id)
    )
    if kind is not None:
        stmt = stmt.where(Feedback.kind == kind)
    if driver_id is not None:
        stmt = stmt.where(Feedback.driver_id == driver_id)
    if bus_id is not None:
        stmt = stmt.where(Feedback.bus_id == bus_id)
    if q and q.strip():
        like = f"%{q.strip().lower()}%"
        stmt = stmt.where(or_(func.lower(Feedback.comment).like(like), func.lower(student.name).like(like)))
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.execute(stmt.order_by(Feedback.created_at.desc(), Feedback.id.desc()).limit(page_size).offset((page - 1) * page_size)).all()
    items = [
        FeedbackOut(
            id=f.id, kind=f.kind, rating=f.rating, comment=f.comment, created_at=f.created_at,
            student_name=sname, bus_id=f.bus_id, bus_number=bnum, driver_id=f.driver_id, driver_name=dname,
        )
        for f, sname, bnum, dname in rows
    ]
    return FeedbackPage(items=items, total=total, page=page, page_size=page_size)