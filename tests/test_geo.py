from datetime import datetime, timedelta

import pytest

from app.services import eta_service, geo_service


def test_haversine_one_degree_of_latitude():
    assert 111_000 < geo_service.haversine_m(31.0, 74.0, 32.0, 74.0) < 111_400


def test_snap_to_straight_route():
    pts = [(31.5, 74.30), (31.5, 74.31), (31.5, 74.32)]
    cum = geo_service.route_cumulative_m(pts)
    along, off = geo_service.project_on_route(pts, 31.50005, 74.315)  # halfway along the second segment, 5 m north
    assert abs(along - (cum[1] + (cum[2] - cum[1]) / 2)) < 5 and 3 < off < 8


def test_before_start_and_after_end_are_clamped():
    pts = [(31.5, 74.30), (31.5, 74.31)]
    assert geo_service.project_on_route(pts, 31.5, 74.29)[0] == 0
    assert abs(geo_service.project_on_route(pts, 31.5, 74.32)[0] - geo_service.route_cumulative_m(pts)[1]) < 0.01


def test_route_that_doubles_back_needs_the_backwards_guard():
    pts = [(31.5, 74.30), (31.5, 74.31), (31.5002, 74.30)]  # out along one road, back along a parallel one
    cum = geo_service.route_cumulative_m(pts)
    free, _ = geo_service.project_on_route(pts, 31.500045, 74.303)  # nearer to the outbound road
    guarded, _ = geo_service.project_on_route(pts, 31.500045, 74.303, min_along_m=cum[1])
    assert free < cum[1] < guarded


def t(seconds):
    return datetime(2026, 1, 1) + timedelta(seconds=seconds)


def test_speed_from_progress():
    assert eta_service.average_speed_kmh([0, 250], [t(0), t(30)]) == pytest.approx(30)  # 250 m in 30 s
    assert eta_service.average_speed_kmh([0, 100], [t(0), t(10)]) == eta_service.DEFAULT_SPEED_KMH  # window too short
    assert eta_service.average_speed_kmh([100], [t(0)]) == eta_service.DEFAULT_SPEED_KMH  # one fix only
    assert eta_service.average_speed_kmh([100, 100], [t(0), t(30)]) == eta_service.MIN_SPEED_KMH  # standing still
    assert eta_service.average_speed_kmh([100, 40], [t(0), t(30)]) == eta_service.MIN_SPEED_KMH  # noise went backwards
    assert eta_service.average_speed_kmh([0, 5000], [t(0), t(30)]) == eta_service.MAX_SPEED_KMH  # GPS jump