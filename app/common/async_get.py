from typing import TypeVar, Type, Generic, Optional, List, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from pydantic import BaseModel
from app.exceptions import APIException

ModelType = TypeVar("ModelType")
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)


class AsyncGetMethodBase(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    def __init__(self, model: Type[ModelType]):
        self.model = model
    async def get(
        self,
        db: AsyncSession,
        id: Optional[Any] = None,
        load_relationships: Optional[List[str]] = None,
        **filters
    ) -> Optional[ModelType]:
        query = select(self.model)
        if load_relationships:
            for rel in load_relationships:
                if hasattr(self.model, rel):
                    query = query.options(selectinload(getattr(self.model, rel)))
        if id is not None:
            query = query.where(self.model.id == id)
        for key, value in filters.items():
            if hasattr(self.model, key):
                query = query.where(getattr(self.model, key) == value)
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_or_404(
        self,
        db: AsyncSession,
        id: Optional[Any] = None,
        error_message: Optional[str] = None,
        load_relationships: Optional[List[str]] = None,
        **filters
    ) -> ModelType:
        obj = await self.get(db, id=id, load_relationships=load_relationships, **filters)
        if not obj:
            message = error_message or f"{self.model.__name__} not found"
            raise APIException(
                status_code=404,
                error_code="NOT_FOUND",
                message=message
            )
        return obj
    async def get_multi(
    self,
    db: AsyncSession,
    skip: int = 0,
    limit: int = 100,
    load_relationships: Optional[List[str]] = None,
    order_by: Optional[Any] = None,  # Add this parameter
    **filters
) -> List[ModelType]:
        query = select(self.model)
        
        if load_relationships:
            for rel in load_relationships:
                if hasattr(self.model, rel):
                    query = query.options(selectinload(getattr(self.model, rel)))
        
        for key, value in filters.items():
            if hasattr(self.model, key):
                query = query.where(getattr(self.model, key) == value)
        
        # Add ordering support
        if order_by is not None:
            query = query.order_by(order_by)
        
        query = query.offset(skip).limit(limit)
        result = await db.execute(query)
        return list(result.scalars().all())
    
    async def filter(
        self,
        db: AsyncSession,
        load_relationships: Optional[List[str]] = None,
        **filters
    ) -> List[ModelType]:
        query = select(self.model)
        if load_relationships:
            for rel in load_relationships:
                if hasattr(self.model, rel):
                    query = query.options(selectinload(getattr(self.model, rel)))
        for key, value in filters.items():
            if hasattr(self.model, key):
                query = query.where(getattr(self.model, key) == value)
        result = await db.execute(query)
        return list(result.scalars().all())
    
    async def all(
        self, 
        db: AsyncSession,
        load_relationships: Optional[List[str]] = None
    ) -> List[ModelType]:
        query = select(self.model)
        if load_relationships:
            for rel in load_relationships:
                if hasattr(self.model, rel):
                    query = query.options(selectinload(getattr(self.model, rel)))
        result = await db.execute(query)
        return list(result.scalars().all())
    
    async def count(self, db: AsyncSession, **filters) -> int:
        query = select(func.count()).select_from(self.model)
        for key, value in filters.items():
            if hasattr(self.model, key):
                query = query.where(getattr(self.model, key) == value)
        result = await db.execute(query)
        return result.scalar_one() or 0
    
    async def exists(self, db: AsyncSession, **filters) -> bool:
        return (await self.count(db, **filters)) > 0
    
    async def first(
        self,
        db: AsyncSession,
        load_relationships: Optional[List[str]] = None,
        **filters
    ) -> Optional[ModelType]:
        query = select(self.model)
        if load_relationships:
            for rel in load_relationships:
                if hasattr(self.model, rel):
                    query = query.options(selectinload(getattr(self.model, rel)))
        for key, value in filters.items():
            if hasattr(self.model, key):
                query = query.where(getattr(self.model, key) == value)
        query = query.limit(1)
        result = await db.execute(query)
        return result.scalar_one_or_none()