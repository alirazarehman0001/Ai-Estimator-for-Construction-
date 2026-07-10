from typing import TypeVar, Type, Generic, Optional, Dict, Any, Tuple, List
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
from pydantic import BaseModel


ModelType = TypeVar("ModelType")
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)


class GetMethodBase(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    def __init__(self, model: Type[ModelType]):
        self.model = model
    def get(
        self,
        db: Session,
        id: Any = None,
        **filters
    ) -> Optional[ModelType]:
        query = db.query(self.model)
        if id is not None:
            return query.filter(self.model.id == id).first()
        for key, value in filters.items():
            if hasattr(self.model, key):
                query = query.filter(getattr(self.model, key) == value)
        return query.first()
    
    def get_or_404(
        self,
        db: Session,
        id: Any = None,
        **filters
    ) -> ModelType:
        obj = self.get(db, id=id, **filters)
        if not obj:
            raise HTTPException(
                status_code=404,
                detail=f"{self.model.__name__} not found"
            )
        return obj
    def get_multi(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        **filters
    ) -> List[ModelType]:
        query = db.query(self.model)
        for key, value in filters.items():
            if hasattr(self.model, key):
                query = query.filter(getattr(self.model, key) == value)
        return query.offset(skip).limit(limit).all()
    
    def filter(
        self,
        db: Session,
        **filters
    ) -> List[ModelType]:
        query = db.query(self.model)
        for key, value in filters.items():
            if hasattr(self.model, key):
                query = query.filter(getattr(self.model, key) == value)
        return query.all()
    
    def all(self, db: Session) -> List[ModelType]:
        return db.query(self.model).all()
    
    def count(self, db: Session, **filters) -> int:
        query = db.query(self.model)
        for key, value in filters.items():
            if hasattr(self.model, key):
                query = query.filter(getattr(self.model, key) == value)
        return query.count()
    def exists(self, db: Session, **filters) -> bool:
        return self.count(db, **filters) > 0