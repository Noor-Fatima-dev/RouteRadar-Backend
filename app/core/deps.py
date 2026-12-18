from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.enums import Role
from app.models.user import User

# auto_error=False so WE return our own error shape when the header is missing
bearer = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    """Read the Bearer token, decode it, load the user. 401 if missing or invalid."""
    if creds is None:
        raise ApiError(401, "NOT_AUTHENTICATED", "Please log in.")
    payload = decode_access_token(creds.credentials)
    try:
        user_id = int(payload["sub"])
    except (KeyError, ValueError):
        raise ApiError(401, "INVALID_TOKEN", "Invalid login token.")
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(401, "INVALID_TOKEN", "This account no longer exists.")
    if not user.is_active:
        raise ApiError(403, "ACCOUNT_DISABLED", "This account has been disabled.")
    return user


def require_role(*roles: Role):
    """Dependency factory. Usage: Depends(require_role(Role.admin)). 403 if the role does not match."""

    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise ApiError(403, "FORBIDDEN", "You do not have access to this.")
        return user

    return checker