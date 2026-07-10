from __future__ import annotations
import logging
from fastapi import BackgroundTasks
from app.services import send_email_verify_otp_email

logger = logging.getLogger(__name__)

# def send_login_otp_email_background(
#     background_tasks: BackgroundTasks,
#     *,
#     to_email: str,
#     otp_code: str,
#     user_name: str = "User",
# ) -> None:
#     from app.services.email_service import send_login_otp_email

#     background_tasks.add_task(send_login_otp_email, to_email, otp_code, user_name)


def send_email_verify_otp_background(
    background_tasks: BackgroundTasks,
    *,
    to_email: str,
    otp_code: str,
    user_name: str = "User",
) -> None:
    background_tasks.add_task(send_email_verify_otp_email, to_email, otp_code, user_name)


# def send_password_reset_otp_background(
#     background_tasks: BackgroundTasks,
#     *,
#     to_email: str,
#     otp_code: str,
#     user_name: str = "User",
# ) -> None:

#     background_tasks.add_task(send_password_reset_otp_email, to_email, otp_code, user_name)


# async def _delete_s3_object(s3_key: str) -> None:
#     from app.services.storage import s3_storage

#     try:
#         await s3_storage.delete_object(s3_key)
#     except Exception:
#         logger.exception("Failed to delete S3 object: %s", s3_key)


# def delete_s3_objects_background(
#     background_tasks: BackgroundTasks,
#     s3_keys: list[str],
# ) -> None:
#     for s3_key in s3_keys:
#         background_tasks.add_task(_delete_s3_object, s3_key)


# def delete_s3_object_background(
#     background_tasks: BackgroundTasks,
#     s3_key: str,
# ) -> None:
#     background_tasks.add_task(_delete_s3_object, s3_key)
