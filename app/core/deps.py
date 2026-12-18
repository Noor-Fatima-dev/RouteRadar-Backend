from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.enums import Role
from app.models.user import User


def get_current_user(db: Session = Depends(get_db)) -> User:
    """Read the Bearer token, decode it, load the user. 401 if missing or invalid.
    (Add the token via fastapi.security.HTTPBearer once you implement this.)"""
    pass


def require_role(*roles: Role):
    """Dependency factory. Usage: Depends(require_role(Role.admin)). 403 if the role does not match."""

    def checker(user: User = Depends(get_current_user)) -> User:
        pass

    return checker
