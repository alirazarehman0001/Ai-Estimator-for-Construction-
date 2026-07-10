import uuid
from datetime import datetime

from sqlalchemy import Column, ForeignKey
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlmodel import Field, Relationship
from typing import TYPE_CHECKING
from app.model.base import BaseModel
from app.schema import OtpPurpose

if TYPE_CHECKING:
    from app.model.user import User

class LoginOtpSession(BaseModel, table=True):
    __tablename__ = "login_otp_sessions"

    user_id: uuid.UUID = Field(
        sa_column=Column(
            PGUUID(as_uuid=True),
            ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        )
    )
    otp_hash: str = Field(max_length=255)
    purpose: OtpPurpose = Field(default=OtpPurpose.LOGIN, index=True)
    expires_at: datetime | None = Field(default=None, index=True)
    used_at: datetime | None = Field(default=None, index=True)

    # Relationships
    user: "User" = Relationship(back_populates="otp_sessions")
