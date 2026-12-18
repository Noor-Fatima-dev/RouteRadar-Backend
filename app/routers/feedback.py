from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.db.session import get_db
from app.models import User
from app.models.enums import Role
from app.schemas.transport import FeedbackIn

router = APIRouter(prefix="/feedback", tags=["feedback"])


@router.post("", status_code=201)
def submit_feedback(body: FeedbackIn, user: User = Depends(require_role(Role.student)), db: Session = Depends(get_db)):
    """Rating needs 1 to 5; a complaint needs a comment. Store the bus's current driver as driver_id."""
    pass
