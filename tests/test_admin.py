from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models import Bus, Feedback, Trip, User
from app.models.enums import FeedbackKind
from app.seed import seed_all


def admin(client):
    with client.session_factory() as db:
        seed_all(db)
    token = client.post("/auth/login", json={"email": "admin@example.com", "password": "demo12345"}).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_students_are_locked_out(client):
    admin(client)
    t = client.post("/auth/login", json={"email": "student1@example.com", "password": "demo12345"}).json()["token"]
    assert client.get("/admin/users", headers={"Authorization": f"Bearer {t}"}).status_code == 403


def test_users_crud_and_protections(client):
    h = admin(client)
    r = client.post("/admin/users", headers=h, json={"name": "Hina", "email": "Hina@Example.com", "role": "driver", "password": "secret123"})
    assert r.status_code == 201 and r.json()["email"] == "hina@example.com"
    uid = r.json()["id"]
    assert client.post("/admin/users", headers=h, json={"name": "H2", "email": "hina@example.com", "role": "driver", "password": "secret123"}).status_code == 409
    assert client.get("/admin/users?role=driver", headers=h).json()[0]["role"] == "driver"
    assert len(client.get("/admin/users?q=hina", headers=h).json()) == 1
    assert client.patch(f"/admin/users/{uid}", headers=h, json={"role": "student"}).json()["role"] == "student"
    me = client.get("/auth/me", headers=h).json()["id"]
    assert client.patch(f"/admin/users/{me}", headers=h, json={"role": "student"}).json()["error"]["code"] == "CANNOT_MODIFY_SELF"
    assert client.delete(f"/admin/users/{me}", headers=h).status_code == 409
    assert client.delete(f"/admin/users/{uid}", headers=h).status_code == 204
    assert client.delete(f"/admin/users/{uid}", headers=h).status_code == 404


def test_driver_with_trip_history_cannot_be_deleted(client):
    h = admin(client)
    with client.session_factory() as db:
        ali, bus = db.scalar(select(User).where(User.email == "ali@example.com")), db.scalar(select(Bus))
        db.add(Trip(bus_id=bus.id, driver_id=ali.id, ended_at=datetime.now(timezone.utc)))
        db.commit()
        ali_id = ali.id
    assert client.delete(f"/admin/users/{ali_id}", headers=h).json()["error"]["code"] == "HAS_HISTORY"


def test_buses_crud(client):
    h = admin(client)
    route_id = client.get("/admin/routes", headers=h).json()[0]["id"]
    r = client.post("/admin/buses", headers=h, json={"number": "Bus 11", "plate": "lea-9999", "routeId": route_id})
    assert r.status_code == 201 and r.json()["plate"] == "LEA-9999" and r.json()["routeName"] == "Route A"
    bid = r.json()["id"]
    assert client.post("/admin/buses", headers=h, json={"number": "bus 11", "plate": "X-1"}).json()["error"]["code"] == "DUPLICATE_BUS"
    assert client.patch(f"/admin/buses/{bid}", headers=h, json={"routeId": None}).json()["routeId"] is None
    assert client.patch(f"/admin/buses/{bid}", headers=h, json={"routeId": 9999}).status_code == 404
    assert client.delete(f"/admin/buses/{bid}", headers=h).status_code == 204


def test_stops_crud(client):
    h = admin(client)
    r = client.post("/admin/stops", headers=h, json={"name": "New Stop", "lat": 31.5, "lng": 74.3})
    assert r.status_code == 201
    sid = r.json()["id"]
    assert client.post("/admin/stops", headers=h, json={"name": "new stop", "lat": 31.5, "lng": 74.3}).status_code == 409
    assert client.post("/admin/stops", headers=h, json={"name": "Bad", "lat": 131.5, "lng": 74.3}).status_code == 422
    assert client.patch(f"/admin/stops/{sid}", headers=h, json={"lat": 31.6}).json()["lat"] == 31.6
    assert client.delete(f"/admin/stops/{sid}", headers=h).status_code == 204
    uet = next(s for s in client.get("/admin/stops", headers=h).json() if s["name"] == "UET")
    assert client.delete(f"/admin/stops/{uet['id']}", headers=h).json()["error"]["code"] == "STOP_IN_USE"


def test_routes_crud(client):
    h = admin(client)
    stops = {s["name"]: s["id"] for s in client.get("/admin/stops", headers=h).json()}
    ids = [stops["Ichhra"], stops["Mall Road"], stops["UET"]]
    r = client.post("/admin/routes", headers=h, json={"name": "Route Z", "stopIds": ids})
    assert r.status_code == 201 and [s["name"] for s in r.json()["stops"]] == ["Ichhra", "Mall Road", "UET"]
    rid = r.json()["id"]
    assert client.post("/admin/routes", headers=h, json={"name": "Route Z", "stopIds": ids}).json()["error"]["code"] == "DUPLICATE_NAME"
    assert client.post("/admin/routes", headers=h, json={"name": "R2", "stopIds": [ids[0], ids[0]]}).json()["error"]["code"] == "DUPLICATE_STOPS"
    assert client.post("/admin/routes", headers=h, json={"name": "R3", "stopIds": [ids[0], 9999]}).json()["error"]["code"] == "UNKNOWN_STOP"
    assert client.post("/admin/routes", headers=h, json={"name": "R4", "stopIds": [ids[0]]}).status_code == 422
    u = client.patch(f"/admin/routes/{rid}", headers=h, json={"name": "Route Zed", "stopIds": list(reversed(ids))}).json()
    assert u["name"] == "Route Zed" and [s["name"] for s in u["stops"]] == ["UET", "Mall Road", "Ichhra"] and [s["order"] for s in u["stops"]] == [1, 2, 3]
    route_a = next(r for r in client.get("/admin/routes", headers=h).json() if r["name"] == "Route A")
    assert client.delete(f"/admin/routes/{route_a['id']}", headers=h).json()["error"]["code"] == "BUS_ASSIGNED"
    assert client.delete(f"/admin/routes/{rid}", headers=h).status_code == 204


def test_overview_statuses(client):
    h = admin(client)
    o = client.get("/admin/overview", headers=h).json()
    assert (o["active"], o["stale"], o["noLocation"], o["total"]) == (0, 0, 3, 3)
    with client.session_factory() as db:
        bus, ali = db.scalar(select(Bus).where(Bus.number == "Bus 03")), db.scalar(select(User).where(User.email == "ali@example.com"))
        bus.last_lat, bus.last_lng, bus.last_location_at = 31.5, 74.3, datetime.now(timezone.utc)
        db.add(Trip(bus_id=bus.id, driver_id=ali.id))
        db.commit()
    o = client.get("/admin/overview", headers=h).json()
    assert o["active"] == 1 and o["buses"][0]["status"] == "live" and o["buses"][0]["driverName"] == "Ali"
    with client.session_factory() as db:
        db.scalar(select(Bus).where(Bus.number == "Bus 03")).last_location_at = datetime.now(timezone.utc) - timedelta(minutes=5)
        db.commit()
    o = client.get("/admin/overview", headers=h).json()
    assert (o["active"], o["stale"], o["noLocation"]) == (0, 1, 2) and o["buses"][0]["status"] == "stale"


def test_feedback_filters_and_pages(client):
    h = admin(client)
    with client.session_factory() as db:
        stu, ali, bus = (db.scalar(select(User).where(User.email == "student1@example.com")), db.scalar(select(User).where(User.email == "ali@example.com")), db.scalar(select(Bus)))
        now = datetime.now(timezone.utc)
        for i in range(12):
            complaint = i % 3 == 0
            db.add(Feedback(student_id=stu.id, bus_id=bus.id, driver_id=ali.id, kind=FeedbackKind.complaint if complaint else FeedbackKind.rating,
                            rating=None if complaint else 4, comment="Left early" if complaint else None, created_at=now - timedelta(hours=i)))
        db.commit()
    p1 = client.get("/admin/feedback?pageSize=5", headers=h).json()
    assert p1["total"] == 12 and len(p1["items"]) == 5 and p1["items"][0]["driverName"] == "Ali" and p1["items"][0]["studentName"] == "Student One"
    assert len(client.get("/admin/feedback?pageSize=5&page=3", headers=h).json()["items"]) == 2
    assert client.get("/admin/feedback?kind=complaint", headers=h).json()["total"] == 4
    assert client.get("/admin/feedback?q=early", headers=h).json()["total"] == 4
    assert client.get("/admin/feedback?kind=nonsense", headers=h).status_code == 422