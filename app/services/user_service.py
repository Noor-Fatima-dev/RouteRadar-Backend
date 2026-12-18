from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.security import hash_password, verify_password
from app.models import User
from app.models.enums import Role


def get_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email.strip().lower()))


def authenticate(db: Session, email: str, password: str) -> User:
    """Return the user, or raise ApiError(401, 'INVALID_CREDENTIALS')."""
    user = get_by_email(db, email)
    # Same message for "no such email" and "wrong password", so attackers can't tell which emails exist
    if user is None or not verify_password(password, user.password_hash):
        raise ApiError(401, "INVALID_CREDENTIALS", "Wrong email or password.")
    if not user.is_active:
        raise ApiError(403, "ACCOUNT_DISABLED", "This account has been disabled.")
    return user


def create_user(db: Session, name: str, email: str, password: str, role: Role) -> User:
    """Hash the password and insert. Raise ApiError(409, 'EMAIL_TAKEN') if the email exists."""
    email = email.strip().lower()
    if get_by_email(db, email):
        raise ApiError(409, "EMAIL_TAKEN", "An account with this email already exists.")
    user = User(name=name.strip(), email=email, password_hash=hash_password(password), role=role)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # two requests with the same email at once
        db.rollback()
        raise ApiError(409, "EMAIL_TAKEN", "An account with this email already exists.")
    db.refresh(user)
    return user