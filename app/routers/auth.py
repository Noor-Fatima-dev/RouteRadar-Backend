from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.security import create_access_token
from app.db.session import get_db
from app.models import User
from app.models.enums import Role
from app.schemas.auth import LoginIn, RegisterIn, TokenOut, UserOut
from app.services import user_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    """Students only: role is always 'student'. 409 if the email is taken."""
    return user_service.create_user(db, body.name, body.email, body.password, Role.student)


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    """Return {token, user}. Used by students, drivers and admins."""
    user = user_service.authenticate(db, body.email, body.password)
    token = create_access_token(user.id, user.role.value)
    return TokenOut(token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user