import logging
from fastapi import APIRouter, Depends, status, BackgroundTasks
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_async_db
from app.schema import (
    RegisterRequest,
    RegisterResponse,
    UserRole,
)

from app.validators import (
    validate_email_available,
)

from app.services import (
    start_email_verify_otp_challenge
)

from app.utils.background_tasks import (
    send_email_verify_otp_background
)

from app.curd import user_crud

logger = logging.getLogger("app.auth")
router = APIRouter(prefix="/auth", tags=["Authentication"])

security = HTTPBearer(auto_error=False)

@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    background_task: BackgroundTasks,
    db: AsyncSession = Depends(get_async_db),
):
    await validate_email_available(db, payload.email)
    user = await user_crud.create_from_register(db, payload)
    otp_code, email = await start_email_verify_otp_challenge(db, user)
    send_email_verify_otp_background(
        background_task,
        to_email=email,
        otp_code=otp_code,
        user_name=user.name,
    )
    logger.info("REGISTER_SUCCESS user_id=%s email=%s", user.id, user.email)
    return RegisterResponse(
        message="Registration successful. Enter the verification code sent to your email.",
        email=email,
    )