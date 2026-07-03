from typing import Any, Dict, List, Optional, Type, TypeVar
from flask_sqlalchemy.model import Model
from app.extensions import db

T = TypeVar('T', bound=Model)


class BaseRepository:
    def __init__(self, model: Type[T]):
        self.model = model

    def get_by_id(self, id: int) -> Optional[T]:
        return self.model.query.get(id)

    def get_all(self, page: int = 1, per_page: int = 20,
                sort_by: str = 'id', sort_order: str = 'desc',
                **filters) -> tuple[List[T], int]:
        query = self.model.query

        for attr, value in filters.items():
            if value is not None:
                if hasattr(self.model, attr):
                    column = getattr(self.model, attr)
                    if isinstance(value, str):
                        query = query.filter(column.ilike(f'%{value}%'))
                    else:
                        query = query.filter(column == value)

        sort_column = getattr(self.model, sort_by, self.model.id)
        if sort_order == 'desc':
            query = query.order_by(sort_column.desc())
        else:
            query = query.order_by(sort_column.asc())

        total = query.count()
        items = query.offset((page - 1) * per_page).limit(per_page).all()

        return items, total

    def create(self, **kwargs) -> T:
        instance = self.model(**kwargs)
        db.session.add(instance)
        db.session.commit()
        return instance

    def update(self, instance: T, **kwargs) -> T:
        for key, value in kwargs.items():
            if value is not None:
                setattr(instance, key, value)
        db.session.commit()
        return instance

    def delete(self, instance: T) -> None:
        db.session.delete(instance)
        db.session.commit()

    def count(self, **filters) -> int:
        query = self.model.query
        for attr, value in filters.items():
            if value is not None:
                query = query.filter(getattr(self.model, attr) == value)
        return query.count()
