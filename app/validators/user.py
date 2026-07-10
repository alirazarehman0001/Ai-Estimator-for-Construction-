from sqlalchemy.ext.asyncio import AsyncSession
from app.validators.auth import email_already_exists, normalize_email
async def validate_email_available(db: AsyncSession, email: str) -> None:
    from app.curd.user import user_crud  # lazy import — breaks the cycle
    if await user_crud.email_exists(db, email):
        raise email_already_exists()