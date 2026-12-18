from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.schemas.transport import BusOut, RouteOut, StopOut

router = APIRouter(tags=["catalog"], dependencies=[Depends(get_current_user)])


@router.get("/routes", response_model=list[RouteOut])
def list_routes(db: Session = Depends(get_db)):
    pass


# IMPORTANT: keep /routes/suggest ABOVE /routes/{route_id}, or "suggest" is read as an id.
@router.get("/routes/suggest", response_model=list[RouteOut])
def suggest_routes(stop_id: int = Query(alias="stopId"), db: Session = Depends(get_db)):
    """FR-07: routes serving a stop."""
    pass


@router.get("/routes/{route_id}", response_model=RouteOut)
def get_route(route_id: int, db: Session = Depends(get_db)):
    pass


@router.get("/stops", response_model=list[StopOut])
def list_stops(db: Session = Depends(get_db)):
    pass


@router.get("/buses", response_model=list[BusOut])
def list_buses(db: Session = Depends(get_db)):
    """Each bus with location, isLive and etas."""
    pass


@router.get("/buses/{bus_id}", response_model=BusOut)
def get_bus(bus_id: int, db: Session = Depends(get_db)):
    pass
