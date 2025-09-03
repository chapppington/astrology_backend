
from schemas.statistics import (
    DashboardStatisticsSchema,
    PartnerStatisticsSchema,
    ChartDataPoint
)
from repositories.users import UsersRepository
from repositories.payments import PaymentsRepository
from repositories.withdrawals import WithdrawalsRepository


class StatisticsService:
    def __init__(self, users_repo=UsersRepository, payments_repo=PaymentsRepository, withdrawals_repo=WithdrawalsRepository):
        self.users_repo = users_repo()
        self.payments_repo = payments_repo()
        self.withdrawals_repo = withdrawals_repo()

    async def get_dashboard(self) -> DashboardStatisticsSchema:
        total_revenue = await self.payments_repo.total_revenue()
        total_withdrawn = await self.withdrawals_repo.total_withdrawn_completed()
        net_profit = max(int(total_revenue) - int(total_withdrawn), 0)
        new_users_30d = await self.users_repo.count_new_users_last_30_days()
        total_users = await self.users_repo.count()
        users_chart_raw = await self.users_repo.users_chart_last_30_days()
        users_chart = [ChartDataPoint(**row) for row in users_chart_raw]
        # График платежей: количество успешных платежей по дням
        payments_chart_raw = await self.payments_repo.payments_chart_last_30_days()
        payments_chart = [ChartDataPoint(**row) for row in payments_chart_raw]
        return DashboardStatisticsSchema(
            total_revenue=total_revenue,
            total_withdrawn_to_partners=total_withdrawn,
            net_profit=net_profit,
            new_users_last_30_days=new_users_30d,
            total_users=total_users,
            users_chart=users_chart,
            payments_chart=payments_chart,
        )

    async def get_partner_stats(self, partner_id: int) -> PartnerStatisticsSchema:
        # Регистрации пользователей по реф.коду/partner_id
        users_chart_raw = await self.users_repo.users_chart_last_30_days_for_partner(partner_id)
        users_chart = [ChartDataPoint(**row) for row in users_chart_raw]
        # Платежи рефералов партнёра
        payments_chart_raw = await self.payments_repo.payments_chart_last_30_days_for_partner(partner_id)
        payments_chart = [ChartDataPoint(**row) for row in payments_chart_raw]
        return PartnerStatisticsSchema(
            users_chart=users_chart,
            payments_chart=payments_chart,
        )
