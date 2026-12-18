from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import settings
from app.core.errors import ApiError


def _pw_bytes(plain: str) -> bytes:
    return plain.encode("utf-8")[:72]  # bcrypt only reads the first 72 bytes


def hash_password(plain: str) -> str:
    """Return a bcrypt hash of the password."""
    return bcrypt.hashpw(_pw_bytes(plain), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    """Check a password against its hash."""
    try:
        return bcrypt.checkpw(_pw_bytes(plain), hashed.encode("utf-8"))
    except ValueError:  # malformed hash
        return False


def create_access_token(user_id: int, role: str) -> str:
    """Create a signed JWT (sub=user_id, role, exp from ACCESS_TOKEN_MINUTES)."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),  # JWT spec: sub must be a string
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=settings.ACCESS_TOKEN_MINUTES),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    """Decode and verify a JWT. Raise ApiError(401) if invalid or expired."""
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise ApiError(401, "TOKEN_EXPIRED", "Your session has expired. Please log in again.")
    except jwt.InvalidTokenError:
        raise ApiError(401, "INVALID_TOKEN", "Invalid login token.")