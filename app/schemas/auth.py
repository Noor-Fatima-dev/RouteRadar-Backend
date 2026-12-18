from pydantic import EmailStr, Field

from app.models.enums import Role
from app.schemas.common import CamelModel


class RegisterIn(CamelModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginIn(CamelModel):
    email: EmailStr
    password: str


class UserOut(CamelModel):
    id: int
    name: str
    email: EmailStr
    role: Role


class TokenOut(CamelModel):
    token: str
    user: UserOut
