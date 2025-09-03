from abc import ABC, abstractmethod
from typing import Any, List, Optional, Type, Dict

from sqlalchemy import insert, select, update, delete, func, or_, cast, String, Integer, BigInteger

from database.postgres import async_session_factory
from database.mongo import init_beanie_client
from beanie import Document

class AbstractRepository(ABC):
    @abstractmethod
    async def add_one(self, data: dict):
        raise NotImplementedError

    @abstractmethod
    async def find_by_id(self, id: int):
        raise NotImplementedError

    @abstractmethod
    async def find_by_field(self, field: str, value: Any):
        raise NotImplementedError

    @abstractmethod
    async def find_one(self, **filters):
        raise NotImplementedError

    @abstractmethod
    async def find_all(self, **filters):
        raise NotImplementedError

    @abstractmethod
    async def update_one(self, id: int, data: dict):
        raise NotImplementedError

    @abstractmethod
    async def delete_one(self, id: int):
        raise NotImplementedError

    @abstractmethod
    async def delete_many(self, **filters):
        raise NotImplementedError

    @abstractmethod
    async def exists(self, **filters):
        raise NotImplementedError

    @abstractmethod
    async def count(self, **filters):
        raise NotImplementedError

    @abstractmethod
    async def find_with_pagination(self, page: int = 1, page_size: int = 10, filters: Optional[Dict[str, Any]] = None, **filters_kwargs):
        raise NotImplementedError

class SQLAlchemyRepository(AbstractRepository):

    model = None

    async def add_one(self, data: dict):
        async with async_session_factory() as session:
            stmt = insert(self.model).values(**data).returning(self.model.id)
            res = await session.execute(stmt)
            await session.commit()

            return res.scalar_one()

    async def find_by_id(self, id: int):
        async with async_session_factory() as session:
            stmt = select(self.model).where(self.model.id == id)
            res = await session.execute(stmt)
            result = res.scalar_one_or_none()
            
            return result.to_read_model() if result else None

    async def find_by_field(self, field: str, value: Any):
        async with async_session_factory() as session:
            field_obj = getattr(self.model, field)
            stmt = select(self.model).where(field_obj == value)
            res = await session.execute(stmt)
            result = res.scalar_one_or_none()
            
            return result.to_read_model() if result else None

    async def find_one(self, **filters):
        async with async_session_factory() as session:
            stmt = select(self.model)
            
            for field, value in filters.items():
                field_obj = getattr(self.model, field)
                stmt = stmt.where(field_obj == value)
            
            res = await session.execute(stmt)
            result = res.scalar_one_or_none()
            
            return result.to_read_model() if result else None

    async def find_all(self, **filters):
        async with async_session_factory() as session:
            stmt = select(self.model)
            
            for field, value in filters.items():
                field_obj = getattr(self.model, field)
                stmt = stmt.where(field_obj == value)
            
            res = await session.execute(stmt)
            results = [row[0].to_read_model() for row in res.all()]
            
            return results

    async def update_one(self, id: int, data: dict):
        async with async_session_factory() as session:
            stmt = update(self.model).where(self.model.id == id).values(**data).returning(self.model.id)
            res = await session.execute(stmt)
            await session.commit()
            
            return res.scalar_one()

    async def delete_one(self, id: int):
        async with async_session_factory() as session:
            stmt = delete(self.model).where(self.model.id == id).returning(self.model.id)
            res = await session.execute(stmt)
            await session.commit()
            
            return res.scalar_one()

    async def delete_many(self, **filters):
        async with async_session_factory() as session:
            stmt = delete(self.model)
            
            for field, value in filters.items():
                field_obj = getattr(self.model, field)
                stmt = stmt.where(field_obj == value)
            
            res = await session.execute(stmt)
            await session.commit()
            
            return f"Deleted {res.rowcount} records"

    async def exists(self, **filters):
        async with async_session_factory() as session:
            stmt = select(func.count(self.model.id))
            
            for field, value in filters.items():
                field_obj = getattr(self.model, field)
                stmt = stmt.where(field_obj == value)
            
            res = await session.execute(stmt)
            count = res.scalar()
            
            return count > 0

    async def count(self, **filters):
        async with async_session_factory() as session:
            stmt = select(func.count(self.model.id))
            
            for field, value in filters.items():
                field_obj = getattr(self.model, field)
                stmt = stmt.where(field_obj == value)
            
            res = await session.execute(stmt)
            return res.scalar()

    async def find_with_pagination(self, page: int = 1, page_size: int = 10, filters: Optional[Dict[str, Any]] = None, **filters_kwargs):
        async with async_session_factory() as session:
            stmt = select(self.model)
            
            effective_filters = filters or filters_kwargs
            for field, value in effective_filters.items():
                field_obj = getattr(self.model, field)
                stmt = stmt.where(field_obj == value)
            
            # Сортировка: по умолчанию новые сверху (created_at DESC, иначе id DESC)
            try:
                created_at_column = getattr(self.model, "created_at")
                stmt = stmt.order_by(created_at_column.desc())
            except AttributeError:
                stmt = stmt.order_by(self.model.id.desc())

            # Добавляем пагинацию
            offset = (page - 1) * page_size
            stmt = stmt.offset(offset).limit(page_size)
            
            res = await session.execute(stmt)
            results = [row[0].to_read_model() for row in res.all()]
            
            # Получаем общее количество записей для пагинации
            count_stmt = select(func.count(self.model.id))
            for field, value in effective_filters.items():
                field_obj = getattr(self.model, field)
                count_stmt = count_stmt.where(field_obj == value)
            
            count_res = await session.execute(count_stmt)
            total_count = count_res.scalar()
            
            return {
                "items": results,
                "total": total_count,
                "page": page,
                "page_size": page_size,
                "pages": (total_count + page_size - 1) // page_size
            }

    async def search_with_pagination(
        self,
        page: int,
        page_size: int,
        term: str,
        fields: list[str],
        base_filters: Optional[Dict[str, Any]] = None,
    ):
        """Generic search across provided fields with pagination.
        - Casts numeric columns to string for ILIKE
        - Accepts optional base_filters applied before search (e.g., role=PARTNER)
        """
        async with async_session_factory() as session:
            stmt = select(self.model)

            # Apply base filters if provided
            if base_filters:
                for field, value in base_filters.items():
                    field_obj = getattr(self.model, field)
                    stmt = stmt.where(field_obj == value)

            like_term = f"%{term}%"
            conditions = []
            for field in fields:
                column = getattr(self.model, field)
                # Numeric columns cast to string for ilike
                if isinstance(column.type, (Integer, BigInteger)):
                    conditions.append(cast(column, String).ilike(like_term))
                else:
                    conditions.append(cast(column, String).ilike(like_term))

            if conditions:
                stmt = stmt.where(or_(*conditions))

            # Order newest first when possible
            try:
                stmt = stmt.order_by(self.model.created_at.desc())
            except Exception:
                stmt = stmt.order_by(self.model.id.desc())

            offset = (page - 1) * page_size
            stmt = stmt.offset(offset).limit(page_size)

            res = await session.execute(stmt)
            items = [row[0].to_read_model() for row in res.all()]

            # Count total
            count_stmt = select(func.count(self.model.id))
            if base_filters:
                for field, value in base_filters.items():
                    field_obj = getattr(self.model, field)
                    count_stmt = count_stmt.where(field_obj == value)
            if conditions:
                count_stmt = count_stmt.where(or_(*conditions))

            count_res = await session.execute(count_stmt)
            total = count_res.scalar() or 0

            return {
                "items": items,
                "total": total,
                "page": page,
                "page_size": page_size,
                "pages": (total + page_size - 1) // page_size,
            }


# MongoDB repository based on Beanie (non-generic for simpler usage)
class MongoDBRepository(AbstractRepository):
    model: Optional[Type[Document]] = None  # Beanie Document class

    def __init__(self, model: Optional[Type[Document]] = None):
        if model is not None:
            self.model = model

    async def _ensure_init(self) -> None:
        if self.model is None:
            raise ValueError("MongoDBRepository.model must be set to a Beanie Document class")
        # Users of this repository should call init_beanie_client once at startup,
        # but we defensively allow lazy initialization if needed.
        await init_beanie_client([self.model])

    async def add_one(self, data: dict):
        await self._ensure_init()
        doc = self.model(**data)
        result = await doc.insert()
        return str(result.id)

    async def find_by_id(self, id: Any):
        await self._ensure_init()
        doc = await self.model.get(id)
        return doc

    async def find_by_field(self, field: str, value: Any):
        await self._ensure_init()
        doc = await self.model.find_one({field: value})
        return doc

    async def find_one(self, **filters):
        await self._ensure_init()
        doc = await self.model.find_one(filters)
        return doc

    async def find_all(self, **filters):
        await self._ensure_init()
        cursor = self.model.find(filters)
        return await cursor.to_list()

    async def update_one(self, id: Any, data: dict):
        await self._ensure_init()
        doc = await self.model.get(id)
        if not doc:
            return None
        await doc.set(data)
        return str(doc.id)

    async def delete_one(self, id: Any):
        await self._ensure_init()
        doc = await self.model.get(id)
        if not doc:
            return None
        await doc.delete()
        return str(id)

    async def delete_many(self, **filters):
        await self._ensure_init()
        # В Beanie используем find().delete() для удаления множества документов
        cursor = self.model.find(filters)
        result = await cursor.delete()
        return f"Deleted {result.deleted_count} documents"

    async def exists(self, **filters):
        await self._ensure_init()
        return await self.model.find_one(filters) is not None

    async def count(self, **filters):
        await self._ensure_init()
        return await self.model.find(filters).count()

    async def find_with_pagination(self, page: int = 1, page_size: int = 10, filters: Optional[Dict[str, Any]] = None, **filters_kwargs):
        await self._ensure_init()
        effective_filters = filters or filters_kwargs
        cursor = (
            self.model.find(effective_filters)
            .skip((page - 1) * page_size)
            .limit(page_size)
        )
        items = await cursor.to_list()
        total = await self.model.find(effective_filters).count()
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": (total + page_size - 1) // page_size,
        }