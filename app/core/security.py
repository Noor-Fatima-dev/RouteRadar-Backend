def hash_password(plain: str) -> str:
    """Return a bcrypt hash of the password."""
    pass


def verify_password(plain: str, hashed: str) -> bool:
    """Check a password against its hash."""
    pass


def create_access_token(user_id: int, role: str) -> str:
    """Create a signed JWT (sub=user_id, role, exp from ACCESS_TOKEN_MINUTES)."""
    pass


def decode_access_token(token: str) -> dict:
    """Decode and verify a JWT. Raise ApiError(401) if invalid or expired."""
    pass
