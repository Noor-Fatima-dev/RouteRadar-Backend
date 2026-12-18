# UET Bus Tracking: backend skeleton (FastAPI)

Every endpoint, schema, model and function exists. **Function bodies are `pass`**, so you only write the logic.
Start the server and open `/docs` to see all endpoints right away.

## Run it
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # then edit it
alembic revision --autogenerate -m "initial"           # first migration
alembic upgrade head
uvicorn app.main:app --reload                          # http://localhost:8000/docs
pytest
```
With no `.env`, it uses a local SQLite file so you can start immediately. Use Postgres for the real thing.

## Folder map
```
app/
  main.py            FastAPI + socket.io, CORS, routers, cleanup loop   (already wired)
  core/              config, security (JWT, hashing), deps (auth guards), errors
  db/                Base, engine and session
  models/            tables (columns are written; add logic elsewhere)
  schemas/           request and response shapes (camelCase JSON for the frontend)
  routers/           HTTP endpoints, thin: call services
  services/          ALL the real logic lives here
  realtime/socket.py socket.io events and emit helpers
  tasks/cleanup.py   deletes old location history
  seed.py            demo data
alembic/             migrations
tests/               health test + one skipped test per business rule
```

## Endpoints
| Area | Method and path | Who |
|---|---|---|
| Auth | POST /auth/register, POST /auth/login, GET /auth/me | public / any |
| Catalog | GET /routes, /routes/suggest?stopId=, /routes/{id}, /stops, /buses, /buses/{id} | logged in |
| Alerts | GET, POST /subscriptions; DELETE /subscriptions/{id} | student |
| Feedback | POST /feedback | student |
| Driver | GET /driver/buses; GET /driver/trip/active; POST /driver/trips; POST /driver/trips/{id}/end; POST /driver/location | driver |
| Admin | GET /admin/overview; CRUD /admin/users, /admin/buses, /admin/stops, /admin/routes; GET /admin/feedback | admin |
| Meta | GET /health | public |
| Socket.io | client emits `join_bus`, `leave_bus`; server emits `bus:location`, `trip:status`, `bus:approaching` | logged in |

Errors must use `{ "error": { "code", "message" } }` (raise `ApiError`).

## Business rules (put each one in a service and finish its test in `tests/test_rules.py`)
1. Live only if the location is under 30 s old, decided by the server.
2. Never send an approaching alert from stale data.
3. One alert per student per trip (`last_notified_trip_id`).
4. One active trip per bus (and per driver): partial unique indexes are in `models/transport.py`.
5. Reject locations with accuracy over 50 m or a future timestamp.
6. ETA = remaining distance along the route / recent average speed, on the server.
7. Delete location history after `HISTORY_RETENTION_DAYS` (default 3).
8. Admin routes need the admin role; feedback is never readable by students.

## Suggested order of work
1. `core/security.py`, `core/deps.py`, `core/errors.py`, `services/user_service.py`, `routers/auth.py`
2. `seed.py`, then `routers/catalog.py` and `services/route_service.py`
3. Admin CRUD (`routers/admin.py`)
4. Driver flow: `trip_service.py`, `location_service.py`, `routers/driver.py`
5. `eta_service.py` and `geo_service.py`
6. `realtime/socket.py`, `notification_service.py`, then subscriptions and feedback

## Notes and assumptions
- These routes and shapes are **my assumptions** based on our planning, not your contract v0.1. Compare them and change the code, not the contract.
- **Driver picks the bus** (`GET /driver/buses`, `POST /driver/trips` with `busId`). The contract currently says "assigned bus", so agree on this change.
- Everything is synchronous SQLAlchemy, which is simplest. The endpoints that emit socket events are `async def`, which is fine for a demo.
- Run with `app.main:app` (not `api`): it is the combined FastAPI and socket.io app.

## Deploy on Render
- Web service. Build: `pip install -r requirements.txt`. Start: `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT` (also in `render.yaml`).
- Env vars: `DATABASE_URL` (Aiven or Neon, keep `?sslmode=require`), `JWT_SECRET`, `CORS_ORIGINS` (your frontend URL).
- The free instance sleeps. Open `/health` before a demo.
- The database URL must start with `postgresql+psycopg2://`.
