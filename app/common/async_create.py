from typing import TypeVar, Type, Generic, Optional, Dict, Any, Tuple, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from pydantic import BaseModel
from sqlalchemy import select
from app.exceptions import APIException

ModelType = TypeVar("ModelType")
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)


class AsyncCreateMethodBase(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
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
    async def create(
        self,
        db: AsyncSession,
        obj_in: CreateSchemaType | Dict[str, Any],
        commit: bool = True
    ) -> ModelType:
        if isinstance(obj_in, dict):
            obj_data = obj_in
        else:
            obj_data = obj_in.model_dump(exclude_unset=True)
        db_obj = self.model(**obj_data)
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
    
    async def get_or_create(
        self,
        db: AsyncSession,
        defaults: Optional[Dict[str, Any]] = None,
        commit: bool = True,
        **filters
    ) -> Tuple[ModelType, bool]:
        obj = await self.get(db, **filters)
        if obj:
            return obj, False
        create_data = {**filters}
        if defaults:
            create_data.update(defaults)
        obj = await self.create(db, create_data, commit=commit)
        return obj, True
    async def bulk_create(
        self,
        db: AsyncSession,
        objs_in: List[CreateSchemaType | Dict[str, Any]],
        commit: bool = True
    ) -> List[ModelType]:
        db_objs = []
        for obj_in in objs_in:
            if isinstance(obj_in, dict):
                obj_data = obj_in
            else:
                obj_data = obj_in.model_dump(exclude_unset=True)
            db_obj = self.model(**obj_data)
            db_objs.append(db_obj)
        
        db.add_all(db_objs)
        if commit:
            try:
                await db.commit()
                for db_obj in db_objs:
                    await db.refresh(db_obj)
            except IntegrityError as e:
                await db.rollback()
                raise APIException(
                    status_code=400,
                    error_code="INTEGRITY_ERROR",
                    message=f"Database integrity error: {str(e)}"
                )
        return db_objs
