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
    def update(
        self,
        db: Session,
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
                db.commit()
                db.refresh(db_obj)
            except IntegrityError as e:
                db.rollback()
                raise HTTPException(
                    status_code=400,
                    detail=f"Database integrity error: {str(e)}"
                )
        return db_obj
    
    def update_by_id(
        self,
        db: Session,
        id: Any,
        obj_in: UpdateSchemaType | Dict[str, Any],
        commit: bool = True
    ) -> Optional[ModelType]:
        db_obj = self.get(db, id=id)
        if not db_obj:
            return None
        return self.update(db, db_obj, obj_in, commit=commit)
    
    def get_or_update(
        self,
        db: Session,
        obj_in: UpdateSchemaType | Dict[str, Any],
        commit: bool = True,
        **filters
    ) -> Tuple[Optional[ModelType], bool]:
        obj = self.get(db, **filters)
        if not obj:
            return None, False
        updated_obj = self.update(db, obj, obj_in, commit=commit)
        return updated_obj, True
    
    def update_or_create(
        self,
        db: Session,
        defaults: Optional[Dict[str, Any]] = None,
        commit: bool = True,
        **filters
    ) -> Tuple[ModelType, bool]:
        obj = self.get(db, **filters)
        if obj:
            if defaults:
                obj = self.update(db, obj, defaults, commit=commit)
            return obj, False
        create_data = {**filters}
        if defaults:
            create_data.update(defaults)
        obj = self.create(db, create_data, commit=commit)
        return obj, True