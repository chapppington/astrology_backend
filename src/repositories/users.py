from models.users import User
from utils.repository import SQLAlchemyRepository
from sqlalchemy import text, select, or_, cast, String, Integer, BigInteger
from database.postgres import async_session_factory
from typing import Optional, Dict

class UsersRepository(SQLAlchemyRepository):
    model = User

    async def count_new_users_last_30_days(self):
        async with async_session_factory() as session:
            stmt = text("""
                SELECT COUNT(*) FROM users
                WHERE created_at >= NOW() - INTERVAL '30 days'
            """)
            result = await session.execute(stmt)
            return result.scalar() or 0

    async def users_chart_last_30_days(self):
        async with async_session_factory() as session:
            stmt = text("""
                SELECT DATE(created_at) as date, COUNT(*) as value
                FROM users
                WHERE created_at >= NOW() - INTERVAL '30 days'
                GROUP BY DATE(created_at)
                ORDER BY date
            """)
            result = await session.execute(stmt)
            return [{"date": str(row.date), "value": row.value} for row in result.fetchall()]

    async def users_chart_last_30_days_for_partner(self, partner_id: int):
        async with async_session_factory() as session:
            stmt = text("""
                SELECT DATE(created_at) as date, COUNT(*) as value
                FROM users
                WHERE partner_id = :partner_id AND created_at >= NOW() - INTERVAL '30 days'
                GROUP BY DATE(created_at)
                ORDER BY date
            """)
            result = await session.execute(stmt, {"partner_id": partner_id})
            return [{"date": str(row.date), "value": row.value} for row in result.fetchall()]

    async def search_with_pagination(self, page: int, page_size: int, term: str, fields: list[str], base_filters: Optional[Dict[str, object]] = None):
        """Поиск по нескольким полям с пагинацией.
        - Поддерживает частичный поиск ILIKE по строкам и числам (через cast)
        - Поддерживает base_filters для предварительной фильтрации (например, partner_id)
        Поля должны быть из модели User: например first_name, username, telegram_user_id.
        """
        async with async_session_factory() as session:
            stmt = select(self.model)

            # Применяем базовые фильтры, если переданы (например, partner_id)
            if base_filters:
                for field, value in base_filters.items():
                    column = getattr(self.model, field)
                    stmt = stmt.where(column == value)

            like_term = f"%{term}%"
            conditions = []
            for field in fields:
                column = getattr(self.model, field)
                # Числовые колонки (Integer/BigInteger) приводим к строке для ILIKE
                if isinstance(column.type, (Integer, BigInteger)):
                    conditions.append(cast(column, String).ilike(like_term))
                else:
                    conditions.append(column.ilike(like_term))

            if conditions:
                stmt = stmt.where(or_(*conditions))

            # Сортировка: новые сверху
            try:
                stmt = stmt.order_by(self.model.created_at.desc())
            except Exception:
                stmt = stmt.order_by(self.model.id.desc())

            # Пагинация
            offset = (page - 1) * page_size
            stmt = stmt.offset(offset).limit(page_size)

            res = await session.execute(stmt)
            items = [row[0].to_read_model() for row in res.all()]

            # Подсчет общего количества
            count_stmt = select(text("count(*)")).select_from(self.model)
            if base_filters:
                for field, value in base_filters.items():
                    column = getattr(self.model, field)
                    count_stmt = count_stmt.where(column == value)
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