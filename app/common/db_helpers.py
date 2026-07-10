from typing import TypeVar, Type, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import status
from app.exceptions import APIException

ModelType = TypeVar("ModelType")


async def get_by_email(
    db: AsyncSession,
    model: Type[ModelType],
    email: str
) -> Optional[ModelType]:
    result = await db.execute(
        select(model).where(model.email == email)
    )
    return result.scalar_one_or_none()


async def get_by_id(
    db: AsyncSession,
    model: Type[ModelType],
    id: str
) -> Optional[ModelType]:
    result = await db.execute(
        select(model).where(model.id == id)
    )
    return result.scalar_one_or_none()


async def get_or_404(
    db: AsyncSession,
    model: Type[ModelType],
    error_message: Optional[str] = None,
    **filters
) -> ModelType:
    query = select(model)
    for key, value in filters.items():
        if hasattr(model, key):
            query = query.where(getattr(model, key) == value)
    
    result = await db.execute(query)
    obj = result.scalar_one_or_none()
    
    if not obj:
        message = error_message or f"{model.__name__} not found"
        raise APIException(
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="NOT_FOUND",
            message=message
        )
    
    return obj


async def get_or_none(
    db: AsyncSession,
    model: Type[ModelType],
    **filters
) -> Optional[ModelType]:
    query = select(model)
    for key, value in filters.items():
        if hasattr(model, key):
            query = query.where(getattr(model, key) == value)
    
    result = await db.execute(query)
    return result.scalar_one_or_none()
