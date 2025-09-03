from models.withdrawals import Withdrawal, WithdrawalStatus
from utils.repository import SQLAlchemyRepository
from sqlalchemy import func, select
from database.postgres import async_session_factory


class WithdrawalsRepository(SQLAlchemyRepository):
    model = Withdrawal

    async def total_withdrawn_completed(self) -> int:
        """Сумма выплаченных партнёрам звёзд (статус COMPLETED)."""
        async with async_session_factory() as session:
            stmt = select(func.sum(Withdrawal.stars_amount)).where(
                Withdrawal.status == WithdrawalStatus.COMPLETED
            )
            result = await session.execute(stmt)
            return int(result.scalar() or 0)
