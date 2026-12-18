from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models import Bus, LocationUpdate
from app.seed import seed_all


def iso(delta_s=0):
    return (datetime.now(timezone.utc) + timedelta(seconds=delta_s)).isoformat()


def login(client, email):
    t = client.post("/auth/login", json={"email": email, "password": "demo12345"}).json()["token"]
    return {"Authorization": f"Bearer {t}"}


def world(client):
    with client.session_factory() as db:
        seed_all(db)
    return login(client, "ali@example.com"), login(client, "sara@example.com"), login(client, "student1@example.com")


def bus_id(client, h, number):
    return next(b["id"] for b in client.get("/driver/buses", headers=h).json() if b["number"] == number)


def loc(trip_id, **kw):
    return {"tripId": trip_id, "lat": 31.55, "lng": 74.33, "accuracy": 10, "timestamp": iso(), **kw}


def test_only_drivers_allowed(client):
    _, _, stu = world(client)
    assert client.get("/driver/buses", headers=stu).status_code == 403


def test_bus_list_and_routeless_buses_hidden(client):
    ali, *_ = world(client)
    with client.session_factory() as db:
        db.add(Bus(number="Bus 99", plate="NOR-1"))
        db.commit()
    buses = client.get("/driver/buses", headers=ali).json()
    assert [b["number"] for b in buses] == ["Bus 03", "Bus 07", "Bus 09"] and all(b["status"] == "available" for b in buses)


def test_start_trip_rules(client):
    ali, sara, _ = world(client)
    b3, b7 = bus_id(client, ali, "Bus 03"), bus_id(client, ali, "Bus 07")
    r = client.post("/driver/trips", headers=ali, json={"busId": b3})
    assert r.status_code == 201 and r.json()["busNumber"] == "Bus 03" and r.json()["routeName"] == "Route A"
    assert client.post("/driver/trips", headers=sara, json={"busId": b3}).json()["error"]["code"] == "BUS_IN_USE"
    assert client.post("/driver/trips", headers=ali, json={"busId": b7}).json()["error"]["code"] == "DRIVER_BUSY"
    assert client.post("/driver/trips", headers=ali, json={"busId": 9999}).status_code == 404
    assert client.get("/driver/trip/active", headers=ali).json()["id"] == r.json()["id"]
    assert client.get("/driver/trip/active", headers=sara).json() is None
    statuses = {b["number"]: b["status"] for b in client.get("/driver/buses", headers=sara).json()}
    assert statuses["Bus 03"] == "in_use" and statuses["Bus 07"] == "available"


def test_bus_without_route_cannot_start(client):
    ali, *_ = world(client)
    with client.session_factory() as db:
        db.add(Bus(number="Bus 99", plate="NOR-1"))
        db.commit()
        bid = db.scalar(select(Bus.id).where(Bus.number == "Bus 99"))
    assert client.post("/driver/trips", headers=ali, json={"busId": bid}).json()["error"]["code"] == "NO_ROUTE"


def test_good_location_makes_bus_live_for_students(client):
    ali, _, stu = world(client)
    b3 = bus_id(client, ali, "Bus 03")
    trip = client.post("/driver/trips", headers=ali, json={"busId": b3}).json()
    bus = client.get(f"/buses/{b3}", headers=stu).json()
    assert bus["tripActive"] is True and bus["isLive"] is False and bus["location"] is None  # trip started, no GPS yet
    assert client.post("/driver/location", headers=ali, json=loc(trip["id"])).json() == {"accepted": True, "reason": None}
    bus = client.get(f"/buses/{b3}", headers=stu).json()
    assert bus["isLive"] is True and bus["location"]["lat"] == 31.55
    with client.session_factory() as db:
        assert len(db.scalars(select(LocationUpdate)).all()) == 1


def test_bad_locations_are_rejected_and_not_stored(client):
    ali, _, stu = world(client)
    b3 = bus_id(client, ali, "Bus 03")
    tid = client.post("/driver/trips", headers=ali, json={"busId": b3}).json()["id"]
    for extra, reason in (({"accuracy": 80}, "LOW_ACCURACY"), ({"timestamp": iso(300)}, "FUTURE_TIMESTAMP"), ({"timestamp": iso(-120)}, "STALE_TIMESTAMP")):
        r = client.post("/driver/location", headers=ali, json=loc(tid, **extra))
        assert r.status_code == 200 and r.json() == {"accepted": False, "reason": reason}
    assert client.get(f"/buses/{b3}", headers=stu).json()["location"] is None
    with client.session_factory() as db:
        assert db.scalars(select(LocationUpdate)).all() == []
    assert client.post("/driver/location", headers=ali, json=loc(tid, lat=200)).status_code == 422


def test_location_guards(client):
    ali, sara, _ = world(client)
    tid = client.post("/driver/trips", headers=ali, json={"busId": bus_id(client, ali, "Bus 03")}).json()["id"]
    assert client.post("/driver/location", headers=sara, json=loc(tid)).status_code == 404  # not her trip
    assert client.post("/driver/location", headers=ali, json=loc(9999)).status_code == 404
    client.post(f"/driver/trips/{tid}/end", headers=ali)
    assert client.post("/driver/location", headers=ali, json=loc(tid)).json()["error"]["code"] == "TRIP_ENDED"


def test_ending_trip_stops_the_bus_being_live_immediately(client):
    ali, sara, stu = world(client)
    b3 = bus_id(client, ali, "Bus 03")
    tid = client.post("/driver/trips", headers=ali, json={"busId": b3}).json()["id"]
    client.post("/driver/location", headers=ali, json=loc(tid))
    assert client.get(f"/buses/{b3}", headers=stu).json()["isLive"] is True
    assert client.post(f"/driver/trips/{tid}/end", headers=sara).status_code == 404  # someone else's trip
    ended = client.post(f"/driver/trips/{tid}/end", headers=ali)
    assert ended.status_code == 200 and ended.json()["endedAt"] is not None
    assert client.post(f"/driver/trips/{tid}/end", headers=ali).status_code == 200  # retried tap is harmless
    bus = client.get(f"/buses/{b3}", headers=stu).json()
    assert bus["isLive"] is False and bus["tripActive"] is False and bus["location"] is not None  # last seen stays
    assert client.get("/driver/trip/active", headers=ali).json() is None
    assert client.post("/driver/trips", headers=sara, json={"busId": b3}).status_code == 201  # bus free again