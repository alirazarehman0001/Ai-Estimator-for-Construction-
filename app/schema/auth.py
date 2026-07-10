from email.policy import default
from enum import Enum
from pydantic import (
    BaseModel,
    EmailStr,
    field_validator
)

from app.validators.auth import default_name_from_email, normalize_email

class UserRole(str, Enum):
    ADMIN = "admin"
    ESTIMATOR = "estimator"
    CUSTOMER = "customer"

class OtpPurpose(str, Enum):
    EMAIL_VERIFY="email_verify"
    LOGIN="login"
    PASSWORD_RESET="password_reset"

class AuthEmailMixin:
    @field_validator("email", mode="before")
    @classmethod
    def _normalize_email(cls, value: str) -> str:
        return normalize_email(value)
    
class RegisterRequest(AuthEmailMixin, BaseModel):
    email: EmailStr
    password: str
    @property
    def default_name(self) -> str:
        return default_name_from_email(self.email)
    
class RegisterResponse(BaseModel):
    email: str 
    require_otp: bool = True

class LoginRequest(AuthEmailMixin, BaseModel):
    email: EmailStr
    password: str

class AuthTokenResponse (BaseModel):
    token_type: str = "bearer"
    access_token: str
    refresh_token: str | None = None
    email: str
    role: UserRole

class LoginResponse(BaseModel):
    require_otp: bool = False
    token_type: str ="bearer"
    access_token: str | None = None
    refresh_token: str | None = None
    email: str
    message: str
    role: UserRole
    
class VerifyOtpRequest(AuthEmailMixin, BaseModel):
    email: EmailStr
    otp_code: str

class VerifyEmailRequest(AuthEmailMixin, BaseModel):
    email: EmailStr
    otp_code: str

class ResendOtpRequest(AuthEmailMixin, BaseModel):
    email: EmailStr

class ResendVerificationRequest(AuthEmailMixin, BaseModel):
    email: EmailStr

class RefreshTokenRequest(BaseModel):
    refresh_token: str

class ForgotPasswordRequest(AuthEmailMixin, BaseModel):
    email: EmailStr

class ResetPasswordRequest(AuthEmailMixin, BaseModel):
    email: EmailStr
    otp_code: str
    new_password: str
