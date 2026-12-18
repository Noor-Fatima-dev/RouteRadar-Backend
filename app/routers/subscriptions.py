from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.db.session import get_db
from app.models import User
from app.models.enums import Role
from app.schemas.transport import SubscriptionIn, SubscriptionOut

router = APIRouter(prefix="/subscriptions", tags=["subscriptions"])
student = Depends(require_role(Role.student))


@router.get("", response_model=list[SubscriptionOut])
def list_subscriptions(user: User = student, db: Session = Depends(get_db)):
    pass


@router.post("", response_model=SubscriptionOut, status_code=201)
def create_subscription(body: SubscriptionIn, user: User = student, db: Session = Depends(get_db)):
    """One subscription per student per stop (409 if it exists)."""
    pass


@router.delete("/{subscription_id}", status_code=204)
def delete_subscription(subscription_id: int, user: User = student, db: Session = Depends(get_db)):
    """Only the owner may delete."""
    pass
