from sqlalchemy.orm import Session

from app.models import User


def get_by_email(db: Session, email: str) -> User | None:
    pass


def authenticate(db: Session, email: str, password: str) -> User:
    """Return the user, or raise ApiError(401, 'INVALID_CREDENTIALS')."""
    pass


def create_user(db: Session, name: str, email: str, password: str, role) -> User:
    """Hash the password and insert. Raise ApiError(409, 'EMAIL_TAKEN') if the email exists."""
    pass
