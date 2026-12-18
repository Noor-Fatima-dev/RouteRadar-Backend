from datetime import datetime, timedelta, timezone

from app.seed import ROUTES, STOPS
from app.services import geo_service
from tests.test_driver import bus_id, iso, login, world

A = [STOPS[n] for n in ROUTES["Route A"]]  # (lat, lng) of Route A's stops, in order


def between(f):
    """A point a fraction f of the way from stop 1 to stop 2 of Route A."""
    return {"lat": A[0][0] + (A[1][0] - A[0][0]) * f, "lng": A[0][1] + (A[1][1] - A[0][1]) * f}


def fix(tid, point, seconds=0, **kw):
    return {"tripId": tid, "accuracy": 10, "timestamp": iso(seconds), **point, **kw}


def etas(client, stu, b):
    return client.get(f"/buses/{b}", headers=stu).json()["etas"]


def stop_ids(client, stu):
    return {s["name"]: s["id"] for s in client.get("/stops", headers=stu).json()}


def test_etas_for_a_live_bus(client):
    ali, _, stu = world(client)
    b3 = bus_id(client, ali, "Bus 03")
    tid = client.post("/driver/trips", headers=ali, json={"busId": b3}).json()["id"]
    assert etas(client, stu, b3) == []  # trip started, but no location yet
    client.post("/driver/location", headers=ali, json=fix(tid, {"lat": A[1][0], "lng": A[1][1]}))  # bus is AT stop 2
    result, ids = etas(client, stu, b3), stop_ids(client, stu)
    assert [e["stopId"] for e in result] == [ids[n] for n in ROUTES["Route A"][1:]]  # stop 1 is behind the bus: left out
    assert result[0]["minutes"] == 0 and result[0]["distanceKm"] == 0  # standing at stop 2
    assert [e["minutes"] for e in result] == sorted(e["minutes"] for e in result)  # further stops take longer
    expected_km = (geo_service.route_cumulative_m(A)[-1] - geo_service.route_cumulative_m(A)[1]) / 1000
    assert abs(result[-1]["distanceKm"] - expected_km) < 0.05  # UET is the end of the route


def test_recent_speed_changes_the_eta(client):
    ali, _, stu = world(client)
    b3 = bus_id(client, ali, "Bus 03")
    uet = stop_ids(client, stu)["UET"]

    tid = client.post("/driver/trips", headers=ali, json={"busId": b3}).json()["id"]
    client.post("/driver/location", headers=ali, json=fix(tid, between(0.05)))  # one fix: default speed
    slow = next(e["minutes"] for e in etas(client, stu, b3) if e["stopId"] == uet)
    client.post(f"/driver/trips/{tid}/end", headers=ali)

    tid = client.post("/driver/trips", headers=ali, json={"busId": b3}).json()["id"]
    client.post("/driver/location", headers=ali, json=fix(tid, between(0.0), seconds=-25))
    client.post("/driver/location", headers=ali, json=fix(tid, between(0.05)))  # 5% of the leg in 25 s: fast
    fast = next(e["minutes"] for e in etas(client, stu, b3) if e["stopId"] == uet)
    assert fast < slow


def test_far_from_route_gives_no_etas(client):
    ali, _, stu = world(client)
    b3 = bus_id(client, ali, "Bus 03")
    tid = client.post("/driver/trips", headers=ali, json={"busId": b3}).json()["id"]
    client.post("/driver/location", headers=ali, json=fix(tid, {"lat": 31.0, "lng": 74.0}))
    bus = client.get(f"/buses/{b3}", headers=stu).json()
    assert bus["isLive"] is True and bus["etas"] == []


def test_no_etas_when_not_live(client):
    ali, _, stu = world(client)
    b3 = bus_id(client, ali, "Bus 03")
    tid = client.post("/driver/trips", headers=ali, json={"busId": b3}).json()["id"]
    client.post("/driver/location", headers=ali, json=fix(tid, between(0.5)))
    assert len(etas(client, stu, b3)) > 0
    client.post(f"/driver/trips/{tid}/end", headers=ali)
    bus = client.get(f"/buses/{b3}", headers=stu).json()
    assert bus["isLive"] is False and bus["etas"] == [] and bus["location"] is not None