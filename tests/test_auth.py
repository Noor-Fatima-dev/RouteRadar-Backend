from app.core.security import hash_password
from app.models import User
from app.models.enums import Role

NEW = {"name": "Noor Fatima", "email": "Noor@Example.com", "password": "secret123"}


def login(client, email="noor@example.com", password="secret123"):
    return client.post("/auth/login", json={"email": email, "password": password})


def test_register_then_login_then_me(client):
    r = client.post("/auth/register", json=NEW)
    assert r.status_code == 201 and r.json()["role"] == "student"
    token = login(client).json()["token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json()["email"] == "noor@example.com"


def test_duplicate_email_is_409(client):
    client.post("/auth/register", json=NEW)
    r = client.post("/auth/register", json={**NEW, "email": "noor@example.com"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "EMAIL_TAKEN"


def test_wrong_password_is_401(client):
    client.post("/auth/register", json=NEW)
    r = login(client, password="nope-nope")
    assert r.status_code == 401 and r.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_errors_use_contract_shape(client):
    assert client.get("/auth/me").json()["error"]["code"] == "NOT_AUTHENTICATED"
    assert client.get("/nowhere").json()["error"]["code"] == "NOT_FOUND"
    r = client.post("/auth/register", json={**NEW, "password": "short"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"


def test_student_cannot_use_admin_routes(client):
    client.post("/auth/register", json=NEW)
    token = login(client).json()["token"]
    r = client.get("/admin/overview", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "FORBIDDEN"


def test_disabled_user_is_blocked(client):
    with client.session_factory() as db:
        db.add(User(name="Off", email="off@example.com", password_hash=hash_password("secret123"), role=Role.driver, is_active=False))
        db.commit()
    assert login(client, "off@example.com").status_code == 403