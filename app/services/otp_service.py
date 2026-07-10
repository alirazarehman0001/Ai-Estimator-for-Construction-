import logging
import uuid
from datetime import datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.curd import user_crud
from app.exceptions import APIException
from app.model import LoginOtpSession, User
from app.schema import OtpPurpose
from app.settings import settings
from app.utils import create_token_pair, generate_otp_code, hash_password, verify_password

logger = logging.getLogger("app.email")


async def _invalidate_user_otp_sessions(
    db: AsyncSession,
    user_id: uuid.UUID,
    purpose: OtpPurpose,
) -> None:
    await db.execute(
        delete(LoginOtpSession).where(
            LoginOtpSession.user_id == user_id,
            LoginOtpSession.purpose == purpose,
            LoginOtpSession.used_at.is_(None),
        )
    )


async def _get_pending_otp_session(
    db: AsyncSession,
    user_id: uuid.UUID,
    purpose: OtpPurpose,
) -> LoginOtpSession | None:
    result = await db.execute(
        select(LoginOtpSession)
        .where(
            LoginOtpSession.user_id == user_id,
            LoginOtpSession.purpose == purpose,
            LoginOtpSession.used_at.is_(None),
            LoginOtpSession.expires_at >= datetime.utcnow(),
        )
        .order_by(LoginOtpSession.created_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def _enforce_resend_cooldown(session: LoginOtpSession) -> None:
    elapsed_seconds = (datetime.utcnow() - session.created_at).total_seconds()
    if elapsed_seconds < settings.OTP_RESEND_COOLDOWN_SECONDS:
        wait_seconds = int(settings.OTP_RESEND_COOLDOWN_SECONDS - elapsed_seconds)
        raise APIException(
            status_code=429,
            error_code="OTP_RESEND_TOO_SOON",
            message=f"Please wait {wait_seconds} seconds before requesting another code.",
        )


async def _start_otp_challenge(
    db: AsyncSession,
    user: User,
    purpose: OtpPurpose,
) -> tuple[str, str]:
    await _invalidate_user_otp_sessions(db, user.id, purpose)

    otp_code = generate_otp_code()
    expires_at = datetime.utcnow() + timedelta(minutes=settings.OTP_EXPIRE_MINUTES)

    session = LoginOtpSession(
        user_id=user.id,
        otp_hash=hash_password(otp_code),
        purpose=purpose,
        expires_at=expires_at,
    )
    db.add(session)
    await db.commit()

    logger.info(
        "OTP_CREATED user_id=%s email=%s purpose=%s expires_at=%s",
        user.id,
        user.email,
        purpose.value,
        expires_at.isoformat(),
    )
    return otp_code, user.email


async def _verify_otp_challenge(
    db: AsyncSession,
    *,
    email: str,
    otp_code: str,
    purpose: OtpPurpose,
) -> User:
    user = await user_crud.first(db, email=email)
    if user is None:
        raise APIException(
            status_code=401,
            error_code="INVALID_OTP",
            message="Invalid verification code.",
        )

    session = await _get_pending_otp_session(db, user.id, purpose)
    if session is None:
        raise APIException(
            status_code=401,
            error_code="INVALID_OTP",
            message="Invalid or expired verification code.",
        )

    if not verify_password(otp_code, session.otp_hash):
        raise APIException(
            status_code=401,
            error_code="INVALID_OTP",
            message="Invalid verification code.",
        )

    session.used_at = datetime.utcnow()
    await db.commit()
    await db.refresh(user)
    return user


async def resend_login_otp(
    db: AsyncSession,
    *,
    email: str,
) -> tuple[str, str, User]:
    user = await user_crud.first(db, email=email)
    if user is None:
        raise APIException(
            status_code=400,
            error_code="NO_PENDING_OTP",
            message="No active verification. Please log in again.",
        )

    pending_session = await _get_pending_otp_session(db, user.id, OtpPurpose.LOGIN)
    if pending_session is None:
        raise APIException(
            status_code=400,
            error_code="NO_PENDING_OTP",
            message="No active verification. Please log in again.",
        )

    await _enforce_resend_cooldown(pending_session)

    otp_code, user_email = await start_login_otp_challenge(db, user)
    logger.info("LOGIN_OTP_RESENT user_id=%s email=%s", user.id, user_email)
    return otp_code, user_email, user


async def start_login_otp_challenge(
    db: AsyncSession,
    user: User,
) -> tuple[str, str]:
    return await _start_otp_challenge(db, user, OtpPurpose.LOGIN)


async def verify_login_otp(
    db: AsyncSession,
    *,
    email: str,
    otp_code: str,
) -> tuple[str, str, str]:
    user = await _verify_otp_challenge(
        db,
        email=email,
        otp_code=otp_code,
        purpose=OtpPurpose.LOGIN,
    )
    access_token, refresh_token = create_token_pair(str(user.id), role=user.role.value)
    logger.info("LOGIN_OTP_VERIFIED user_id=%s", user.id)
    return access_token, refresh_token, user.role.value


async def start_email_verify_otp_challenge(
    db: AsyncSession,
    user: User,
) -> tuple[str, str]:
    return await _start_otp_challenge(db, user, OtpPurpose.EMAIL_VERIFY)


async def resend_email_verify_otp(
    db: AsyncSession,
    *,
    email: str,
) -> tuple[str, str, User] | None:
    user = await user_crud.first(db, email=email)
    if user is None or user.email_verified:
        return None

    pending_session = await _get_pending_otp_session(db, user.id, OtpPurpose.EMAIL_VERIFY)
    if pending_session is not None:
        await _enforce_resend_cooldown(pending_session)

    otp_code, user_email = await start_email_verify_otp_challenge(db, user)
    logger.info("EMAIL_VERIFY_OTP_RESENT user_id=%s email=%s", user.id, user_email)
    return otp_code, user_email, user


async def start_password_reset_challenge(
    db: AsyncSession,
    user: User,
) -> tuple[str, str]:
    return await _start_otp_challenge(db, user, OtpPurpose.PASSWORD_RESET)


async def verify_password_reset_otp(
    db: AsyncSession,
    *,
    email: str,
    otp_code: str,
    new_password: str,
) -> tuple[str, str, str]:
    user = await _verify_otp_challenge(
        db,
        email=email,
        otp_code=otp_code,
        purpose=OtpPurpose.PASSWORD_RESET,
    )
    user.hashed_password = hash_password(new_password)
    user.password_set = True
    await db.commit()
    await db.refresh(user)
    access_token, refresh_token = create_token_pair(str(user.id), role=user.role.value)
    logger.info("PASSWORD_RESET_COMPLETE user_id=%s", user.id)
    return access_token, refresh_token, user.role.value


async def verify_email_verify_otp(
    db: AsyncSession,
    *,
    email: str,
    otp_code: str,
) -> tuple[str, str, str]:
    user = await _verify_otp_challenge(
        db,
        email=email,
        otp_code=otp_code,
        purpose=OtpPurpose.EMAIL_VERIFY,
    )

    if not user.email_verified:
        user.email_verified = True
        await db.commit()
        await db.refresh(user)
        logger.info("EMAIL_VERIFIED user_id=%s email=%s", user.id, user.email)

    access_token, refresh_token = create_token_pair(str(user.id), role=user.role.value)
    return access_token, refresh_token, user.role.value
