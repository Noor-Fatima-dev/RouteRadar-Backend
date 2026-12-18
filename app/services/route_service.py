from sqlalchemy.orm import Session

from app.models import Route
from app.schemas.admin import RouteCreate, RouteUpdate


def route_to_out(route: Route):
    """Build RouteOut with ordered stops (order = position)."""
    pass


def create_route(db: Session, data: RouteCreate) -> Route:
    """Validate: at least 2 stops, no repeats, all stop ids exist. Save RouteStop rows in the given order."""
    pass


def update_route(db: Session, route: Route, data: RouteUpdate) -> Route:
    """Rename and/or replace the ordered stops."""
    pass


def suggest_routes_for_stop(db: Session, stop_id: int) -> list[Route]:
    """Routes that serve the stop (FR-07)."""
    pass
