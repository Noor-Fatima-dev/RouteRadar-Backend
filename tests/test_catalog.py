from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models import Bus, Stop, Trip, User
from app.seed import seed_all


def setup(client):
    with client.session_factory() as db:
        seed_all(db)
    token = client.post("/auth/login", json={"email": "student1@example.com", "password": "demo12345"}).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_seed_twice_makes_no_duplicates(client):
    setup(client)
    with client.session_factory() as db:
        seed_all(db)
        assert len(db.scalars(select(Stop)).all()) == 11
        assert len(db.scalars(select(Bus)).all()) == 3


def test_routes_have_ordered_stops(client):
    h = setup(client)
    routes = client.get("/routes", headers=h).json()
    assert [r["name"] for r in routes] == ["Route A", "Route B", "Route C"]
    a = routes[0]["stops"]
    assert [s["order"] for s in a] == [1, 2, 3, 4, 5] and a[0]["name"] == "Thokar Niaz Baig" and a[-1]["name"] == "UET"


def test_suggest_routes_for_stop(client):
    h = setup(client)
    stops = {s["name"]: s["id"] for s in client.get("/stops", headers=h).json()}
    assert len(client.get(f"/routes/suggest?stopId={stops['UET']}", headers=h).json()) == 3
    assert [r["name"] for r in client.get(f"/routes/suggest?stopId={stops['Ichhra']}", headers=h).json()] == ["Route A"]
    assert client.get("/routes/suggest?stopId=9999", headers=h).status_code == 404


def test_unknown_route_and_login_required(client):
    h = setup(client)
    assert client.get("/routes/9999", headers=h).json()["error"]["code"] == "NOT_FOUND"
    assert client.get("/routes").status_code == 401


def test_bus_liveness(client):
    h = setup(client)
    with client.session_factory() as db:
        bus = db.scalar(select(Bus).where(Bus.number == "Bus 03"))
        driver = db.scalar(select(User).where(User.email == "ali@example.com"))
        bus.last_lat, bus.last_lng = 31.5, 74.3
        bus.last_location_at = datetime.now(timezone.utc) - timedelta(seconds=5)
        db.add(Trip(bus_id=bus.id, driver_id=driver.id))
        db.commit()
        bus_id = bus.id
    b = client.get(f"/buses/{bus_id}", headers=h).json()
    assert b["isLive"] is True and b["tripActive"] is True and b["location"]["lat"] == 31.5

    with client.session_factory() as db:  # location goes stale
        bus = db.get(Bus, bus_id)
        bus.last_location_at = datetime.now(timezone.utc) - timedelta(minutes=6)
        db.commit()
    b = client.get(f"/buses/{bus_id}", headers=h).json()
    assert b["isLive"] is False and b["tripActive"] is True and b["location"] is not None

    with client.session_factory() as db:  # fresh location again, but the trip ended
        bus = db.get(Bus, bus_id)
        bus.last_location_at = datetime.now(timezone.utc)
        db.get(Trip, 1).ended_at = datetime.now(timezone.utc)
        db.commit()
    b = client.get(f"/buses/{bus_id}", headers=h).json()
    assert b["isLive"] is False and b["tripActive"] is False


def test_idle_bus_has_no_location(client):
    h = setup(client)
    buses = client.get("/buses", headers=h).json()
    assert len(buses) == 3 and all(b["location"] is None and not b["isLive"] for b in buses)