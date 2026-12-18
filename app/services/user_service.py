from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.security import hash_password, verify_password
from app.models import Feedback, NotificationSubscription, Trip, User
from app.models.enums import Role
from app.schemas.admin import UserUpdate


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


# ---------- admin ----------
def list_users(db: Session, role: Role | None = None, q: str | None = None) -> list[User]:
    stmt = select(User).order_by(User.name, User.id)
    if role:
        stmt = stmt.where(User.role == role)
    if q and q.strip():
        like = f"%{q.strip().lower()}%"
        stmt = stmt.where(or_(func.lower(User.name).like(like), func.lower(User.email).like(like)))
    return list(db.scalars(stmt).all())


def update_user(db: Session, user: User, data: UserUpdate, acting_admin: User) -> User:
    if user.id == acting_admin.id and ((data.role is not None and data.role != Role.admin) or data.is_active is False):
        raise ApiError(409, "CANNOT_MODIFY_SELF", "You cannot remove your own admin access.")
    if data.name is not None:
        if len(data.name.strip()) < 2:
            raise ApiError(422, "VALIDATION_ERROR", "name: must be at least 2 characters")
        user.name = data.name.strip()
    if data.email is not None:
        email = data.email.strip().lower()
        if email != user.email and get_by_email(db, email):
            raise ApiError(409, "EMAIL_TAKEN", "An account with this email already exists.")
        user.email = email
    if data.role is not None:
        user.role = data.role
    if data.password is not None:
        user.password_hash = hash_password(data.password)
    if data.is_active is not None:
        user.is_active = data.is_active
    db.commit()
    db.refresh(user)
    return user


def delete_user(db: Session, user: User, acting_admin: User) -> None:
    if user.id == acting_admin.id:
        raise ApiError(409, "CANNOT_DELETE_SELF", "You cannot delete your own account.")
    if db.scalar(select(Trip).where(Trip.driver_id == user.id, Trip.ended_at.is_(None))):
        raise ApiError(409, "ACTIVE_TRIP", "This driver has a trip running right now.")
    has_history = db.scalar(select(Trip.id).where(Trip.driver_id == user.id).limit(1)) or db.scalar(
        select(Feedback.id).where((Feedback.student_id == user.id) | (Feedback.driver_id == user.id)).limit(1)
    )
    if has_history:
        raise ApiError(409, "HAS_HISTORY", "This user has trips or feedback on record. Disable the account instead.")
    for sub in db.scalars(select(NotificationSubscription).where(NotificationSubscription.user_id == user.id)).all():
        db.delete(sub)
    db.delete(user)
    db.commit()