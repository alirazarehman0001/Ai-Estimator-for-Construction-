import logging
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formatdate, make_msgid
from typing import Any

import aiosmtplib

from app.settings import settings
from app.utils import render_email_template

logger = logging.getLogger("app.email")


def _smtp_message_id_domain() -> str:
    raw = (settings.SMTP_FROM_EMAIL or "").strip()
    if "@" in raw:
        return raw.rsplit("@", 1)[-1].strip() or "localhost"
    return "localhost"


def log_smtp_configuration() -> None:
    logger.info(
        "SMTP_CONFIGURED host=%s port=%s user=%s from_email=%s from_name=%s validate_certs=%s",
        settings.SMTP_HOST,
        settings.SMTP_PORT,
        settings.SMTP_USER,
        settings.SMTP_FROM_EMAIL,
        settings.SMTP_FROM_NAME,
        settings.SMTP_VALIDATE_CERTS,
    )


async def send_email(
    to_email: str,
    subject: str,
    html_content: str,
    text_content: str | None = None,
    dispatch_label: str | None = None,
) -> bool:
    to_email = (to_email or "").strip()
    if not to_email:
        logger.error("send_email called with empty recipient label=%s", dispatch_label)
        return False

    delivered = False
    failure_text: str | None = None
    try:
        message = MIMEMultipart("alternative")
        message["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
        message["To"] = to_email
        message["Subject"] = subject
        message["Date"] = formatdate(localtime=True)
        message["Message-ID"] = make_msgid(domain=_smtp_message_id_domain())
        if text_content:
            message.attach(MIMEText(text_content, "plain", "utf-8"))
        message.attach(MIMEText(html_content, "html", "utf-8"))

        kwargs: dict[str, Any] = {
            "hostname": settings.SMTP_HOST,
            "port": settings.SMTP_PORT,
            "username": settings.SMTP_USER,
            "password": settings.SMTP_PASSWORD,
            "start_tls": True,
        }
        if not settings.SMTP_VALIDATE_CERTS:
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            kwargs["tls_context"] = ctx

        await aiosmtplib.send(message, **kwargs)
        delivered = True
        return True
    except Exception as exc:
        failure_text = str(exc)
        logger.error(
            "SMTP_SEND_FAILED label=%s to=%s subject=%s detail=%s",
            dispatch_label,
            to_email,
            subject,
            exc,
            exc_info=True,
        )
        return False
    finally:
        if dispatch_label:
            logger.info(
                "EMAIL_DISPATCH label=%s to=%s delivered=%s failure=%s",
                dispatch_label,
                to_email,
                delivered,
                failure_text,
            )

def _email_context(**extra: Any) -> dict[str, Any]:
    return {
        "title": settings.SMTP_FROM_NAME,
        "product_name": settings.PRODUCT_NAME,
        "company_name": settings.COMPANY_NAME,
        "support_email": settings.SMTP_FROM_EMAIL,
        **extra,
    }

async def send_login_otp_email(
    to_email: str,
    otp_code: str,
    user_name: str = "User",
) -> bool:
    try:
        html_content = render_email_template(
            "otp_verification",
            _email_context(
                user_name=user_name,
                otp_code=otp_code,
                expire_minutes=settings.OTP_EXPIRE_MINUTES,
                heading="Verify Your Login",
                intro_message="We received a login request. Please use the code below to complete your login:",
                action_message="Return to the app, enter the code, and complete your login.",
            ),
        )
    except Exception as exc:
        logger.error("LOGIN_OTP_EMAIL_TEMPLATE_FAILED to=%s detail=%s", to_email, exc, exc_info=True)
        return False

    subject = f"Your login verification code — {settings.COMPANY_NAME}"
    return await send_email(to_email, subject, html_content, dispatch_label="Login OTP")


async def send_password_reset_otp_email(
    to_email: str,
    otp_code: str,
    user_name: str = "User",
) -> bool:
    try:
        html_content = render_email_template(
            "otp_verification",
            _email_context(
                user_name=user_name,
                otp_code=otp_code,
                expire_minutes=settings.OTP_EXPIRE_MINUTES,
                heading="Reset Your Password",
                intro_message="We received a password reset request. Please use the code below to reset your password:",
                action_message="Return to the app, enter the code along with your new password to complete the reset.",
            ),
        )
    except Exception as exc:
        logger.error("PASSWORD_RESET_OTP_TEMPLATE_FAILED to=%s detail=%s", to_email, exc, exc_info=True)
        return False

    subject = f"Reset your password — {settings.COMPANY_NAME}"
    return await send_email(to_email, subject, html_content, dispatch_label="Password Reset OTP")


async def send_email_verify_otp_email(
    to_email: str,
    otp_code: str,
    user_name: str = "User",
) -> bool:
    try:
        html_content = render_email_template(
            "otp_verification",
            _email_context(
                user_name=user_name,
                otp_code=otp_code,
                expire_minutes=settings.OTP_EXPIRE_MINUTES,
                heading="Verify Your Email",
                intro_message=(
                    f"Thanks for signing up for {settings.PRODUCT_NAME}. "
                    "Please use the code below to verify your email and activate your account:"
                ),
                action_message="Return to the app, enter the code, and complete your registration.",
            ),
        )
    except Exception as exc:
        logger.error("EMAIL_VERIFY_OTP_TEMPLATE_FAILED to=%s detail=%s", to_email, exc, exc_info=True)
        return False

    subject = f"Verify your email — {settings.COMPANY_NAME}"
    return await send_email(to_email, subject, html_content, dispatch_label="Email Verification OTP")

