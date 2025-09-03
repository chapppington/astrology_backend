from models.payments import Payment, PaymentStatus
from utils.repository import SQLAlchemyRepository
from sqlalchemy import func, select
from database.postgres import async_session_factory
from sqlalchemy import text

class PaymentsRepository(SQLAlchemyRepository):
    model = Payment

    async def total_revenue(self):
        async with async_session_factory() as session:
            stmt = select(func.sum(Payment.amount)).where(Payment.status == PaymentStatus.COMPLETED.value)
            result = await session.execute(stmt)
            return result.scalar() or 0 

    async def payments_chart_last_30_days(self):
        async with async_session_factory() as session:
            stmt = text("""
                SELECT DATE(created_at) as date, COUNT(*) as value
                FROM payments
                WHERE status = :status AND created_at >= NOW() - INTERVAL '30 days'
                GROUP BY DATE(created_at)
                ORDER BY date
            """)
            result = await session.execute(stmt, {"status": PaymentStatus.COMPLETED.value})
            return [{"date": str(row.date), "value": int(row.value)} for row in result.fetchall()]

    async def payments_chart_last_30_days_for_partner(self, partner_id: int):
        async with async_session_factory() as session:
            stmt = text("""
                SELECT DATE(created_at) as date, COUNT(*) as value
                FROM payments
                WHERE partner_id = :partner_id AND status = :status AND created_at >= NOW() - INTERVAL '30 days'
                GROUP BY DATE(created_at)
                ORDER BY date
            """)
            result = await session.execute(
                stmt,
                {"partner_id": partner_id, "status": PaymentStatus.COMPLETED.value},
            )
            return [{"date": str(row.date), "value": int(row.value)} for row in result.fetchall()]

    # search_with_pagination теперь доступен из базового репозитория