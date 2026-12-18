from sqlalchemy.orm import Session

from app.models import Bus
from app.schemas.transport import EtaOut


def average_speed_kmh(db: Session, bus: Bus) -> float:
    """Recent average speed from the last few location updates. Use a sensible default if there is little data."""
    pass


def compute_etas(db: Session, bus: Bus) -> list[EtaOut]:
    """ETA per upcoming stop = remaining distance along the route / recent average speed. Computed on the server only.
    Stops the bus already passed are left out. Return [] if the bus is not live."""
    pass
