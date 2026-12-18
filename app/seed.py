"""Run once: python -m app.seed   (safe to run again: it skips anything that already exists).

Creates demo users, stops, routes and buses so the frontend has something to show.
DEMO ONLY: do not run this against a real production database.
"""
import os

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models import Bus, Route, RouteStop, Stop
from app.models.enums import Role
from app.services.user_service import create_user, get_by_email

PASSWORD = os.getenv("SEED_PASSWORD", "demo12345")  # override with SEED_PASSWORD in .env if you like

USERS = [  # (name, email, role)
    ("Admin", "admin@example.com", Role.admin),
    ("Ali", "ali@example.com", Role.driver),
    ("Sara", "sara@example.com", Role.driver),
    ("Student One", "student1@example.com", Role.student),
    ("Student Two", "student2@example.com", Role.student),
]

# Sample coordinates, approximate. Replace them with real ones from the admin screen later.
STOPS = {
    "Thokar Niaz Baig": (31.4697, 74.2406), "Wahdat Road": (31.5127, 74.3032), "Ichhra": (31.529, 74.3246),
    "Mall Road": (31.556, 74.335), "UET": (31.5788, 74.3573),
    "Shahdara": (31.6219, 74.2989), "Azadi Chowk": (31.5895, 74.3135), "Badami Bagh": (31.592, 74.33),
    "Railway Station": (31.576, 74.336),
    "Model Town": (31.4835, 74.3255), "Fortress Stadium": (31.5339, 74.3571),
}
ROUTES = {  # ordered stop names. "UET" is one shared stop used by all three routes
    "Route A": ["Thokar Niaz Baig", "Wahdat Road", "Ichhra", "Mall Road", "UET"],
    "Route B": ["Shahdara", "Azadi Chowk", "Badami Bagh", "Railway Station", "UET"],
    "Route C": ["Model Town", "Fortress Stadium", "UET"],
}
BUSES = [("Bus 03", "LEA-1234", "Route A"), ("Bus 07", "LEB-5678", "Route B"), ("Bus 09", "LEA-4321", "Route A")]


def seed_users(db: Session) -> None:
    for name, email, role in USERS:
        if not get_by_email(db, email):
            create_user(db, name, email, PASSWORD, role)


def seed_stops_and_routes(db: Session) -> None:
    for name, (lat, lng) in STOPS.items():
        if not db.scalar(select(Stop).where(Stop.name == name)):
            db.add(Stop(name=name, lat=lat, lng=lng))
    db.commit()
    for route_name, stop_names in ROUTES.items():
        if db.scalar(select(Route).where(Route.name == route_name)):
            continue
        route = Route(name=route_name)
        for position, stop_name in enumerate(stop_names, start=1):
            stop = db.scalar(select(Stop).where(Stop.name == stop_name))
            route.route_stops.append(RouteStop(stop_id=stop.id, position=position))
        db.add(route)
    db.commit()


def seed_buses(db: Session) -> None:
    for number, plate, route_name in BUSES:
        if not db.scalar(select(Bus).where(Bus.number == number)):
            route = db.scalar(select(Route).where(Route.name == route_name))
            db.add(Bus(number=number, plate=plate, route_id=route.id))
    db.commit()


def seed_all(db: Session) -> None:
    seed_users(db)
    seed_stops_and_routes(db)
    seed_buses(db)


def main() -> None:
    with SessionLocal() as db:
        seed_all(db)
    print("Seeded. Logins (password for all):", PASSWORD)
    for _, email, role in USERS:
        print(f"  {role.value:8} {email}")


if __name__ == "__main__":
    main()