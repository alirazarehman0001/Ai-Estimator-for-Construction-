from typing import TypeVar, Type, Generic, Optional, Dict, Any, Tuple, List
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
from pydantic import BaseModel


ModelType = TypeVar("ModelType")
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)


class UpdateMethodBase(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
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
    def delete(
        self,
        db: Session,
        id: Any = None,
        db_obj: Optional[ModelType] = None,
        commit: bool = True
    ) -> Optional[ModelType]:
        if db_obj is None:
            if id is None:
                raise ValueError("Either id or db_obj must be provided")
            db_obj = self.get(db, id=id)
        if db_obj is None:
            return None
        db.delete(db_obj)
        if commit:
            db.commit()
        return db_obj
    
    def delete_by_filter(
        self,
        db: Session,
        commit: bool = True,
        **filters
    ) -> int:
        query = db.query(self.model)
        for key, value in filters.items():
            if hasattr(self.model, key):
                query = query.filter(getattr(self.model, key) == value)
        count = query.count()
        query.delete(synchronize_session=False)
        if commit:
            db.commit()
        return count
    
    def get_or_delete(
        self,
        db: Session,
        commit: bool = True,
        **filters
    ) -> Tuple[Optional[ModelType], bool]:
        obj = self.get(db, **filters)
        if not obj:
            return None, False
        db.delete(obj)
        if commit:
            db.commit()
        return obj, True