from fastapi.testclient import TestClient

from app.main import api


def test_health():
    assert TestClient(api).get("/health").json() == {"status": "ok"}
