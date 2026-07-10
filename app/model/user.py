from sqlmodel import Field, Relationship
from typing import TYPE_CHECKING, List
from app.model.base import BaseModel
from app.schema import UserRole

if TYPE_CHECKING:
    from app.model.login_otp_session import LoginOtpSession


class User(BaseModel, table=True):
    __tablename__ = "users"

    email: str = Field(unique=True, index=True, max_length=255)
    name: str = Field(max_length=50)
    hashed_password: str | None = Field(default=None, max_length=255)
    role: UserRole = Field(default=UserRole.CUSTOMER, index=True)
    is_verified: bool = Field(default=False)
    is_active: bool = Field(default=True)

    otp_sessions: List["LoginOtpSession"] = Relationship(back_populates="user")