from typing import TypeVar, Type, Generic, Optional, Dict, Any, Tuple, List
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
from pydantic import BaseModel


ModelType = TypeVar("ModelType")
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)


class CreateMethodBase(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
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
    def create(
        self,
        db: Session,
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
                db.commit()
                db.refresh(db_obj)
            except IntegrityError as e:
                db.rollback()
                raise HTTPException(
                    status_code=400,
                    detail=f"Database integrity error: {str(e)}"
                )
        return db_obj
    def get_or_create(
        self,
        db: Session,
        defaults: Optional[Dict[str, Any]] = None,
        commit: bool = True,
        **filters
    ) -> Tuple[ModelType, bool]:
        obj = self.get(db, **filters)
        if obj:
            return obj, False
        create_data = {**filters}
        if defaults:
            create_data.update(defaults)
        obj = self.create(db, create_data, commit=commit)
        return obj, True
    def bulk_create(
        self,
        db: Session,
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
                db.commit()
                for db_obj in db_objs:
                    db.refresh(db_obj)
            except IntegrityError as e:
                db.rollback()
                raise HTTPException(
                    status_code=400,
                    detail=f"Database integrity error: {str(e)}"
                )
        
        return db_objs