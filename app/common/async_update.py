from typing import TypeVar, Type, Generic, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select
from pydantic import BaseModel

from app.exceptions import APIException

ModelType = TypeVar("ModelType")
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)


class AsyncUpdateMethodBase(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    def __init__(self, model: Type[ModelType]):
        self.model = model

    async def get(
        self,
        db: AsyncSession,
        id: Optional[Any] = None,
        **filters
    ) -> Optional[ModelType]:
        query = select(self.model)
        if id is not None:
            query = query.where(self.model.id == id)
        for key, value in filters.items():
            if hasattr(self.model, key):
                query = query.where(getattr(self.model, key) == value)
        result = await db.execute(query)
        return result.scalar_one_or_none()

    async def update(
        self,
        db: AsyncSession,
        db_obj: ModelType,
        obj_in: UpdateSchemaType | Dict[str, Any],
        commit: bool = True
    ) -> ModelType:
        if isinstance(obj_in, dict):
            update_data = obj_in
        else:
            update_data = obj_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            if hasattr(db_obj, field):
                setattr(db_obj, field, value)
        db.add(db_obj)
        if commit:
            try:
                await db.commit()
                await db.refresh(db_obj)
            except IntegrityError as e:
                await db.rollback()
                raise APIException(
                    status_code=400,
                    error_code="INTEGRITY_ERROR",
                    message=f"Database integrity error: {str(e)}"
                )
        return db_obj

    async def update_by_id(
        self,
        db: AsyncSession,
        id: Any,
        obj_in: UpdateSchemaType | Dict[str, Any],
        commit: bool = True
    ) -> Optional[ModelType]:
        db_obj = await self.get(db, id=id)
        if not db_obj:
            return None
        return await self.update(db, db_obj, obj_in, commit=commit)
