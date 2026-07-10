from typing import TypeVar, Type, Generic, Optional, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

ModelType = TypeVar("ModelType")
CreateSchemaType = TypeVar("CreateSchemaType", bound=object)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=object)


class AsyncDeleteMethodBase(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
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

    async def delete(
        self,
        db: AsyncSession,
        id: Optional[Any] = None,
        db_obj: Optional[ModelType] = None,
        commit: bool = True
    ) -> Optional[ModelType]:
        if db_obj is None:
            if id is None:
                raise ValueError("Either id or db_obj must be provided")
            db_obj = await self.get(db, id=id)
        if db_obj is None:
            return None
        await db.delete(db_obj)
        if commit:
            await db.commit()
        return db_obj

    async def delete_by_filter(
        self,
        db: AsyncSession,
        commit: bool = True,
        **filters
    ) -> int:
        query = delete(self.model)
        for key, value in filters.items():
            if hasattr(self.model, key):
                query = query.where(getattr(self.model, key) == value)
        result = await db.execute(query)
        if commit:
            await db.commit()
        return result.rowcount or 0
