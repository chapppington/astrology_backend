from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class ChartDataPoint(BaseModel):
    """Точка данных для графика"""
    date: str = Field(..., description="Дата в формате YYYY-MM-DD")
    value: int = Field(..., description="Значение")


class DashboardStatisticsSchema(BaseModel):
    """Схема для общей статистики панели администратора"""
    total_revenue: int = Field(..., description="Общая выручка")
    total_withdrawn_to_partners: int = Field(..., description="Выплачено партнерам (COMPLETED)")
    net_profit: int = Field(..., description="Чистая прибыль = выручка - выплаты партнерам")
    new_users_last_30_days: int = Field(..., description="Новых пользователей за месяц")
    total_users: int = Field(..., description="Всего пользователей")
    users_chart: List[ChartDataPoint] = Field(..., description="График пользователей за 30 дней")
    payments_chart: List[ChartDataPoint] = Field(..., description="График платежей (кол-во) за 30 дней")


class PartnerStatisticsSchema(BaseModel):
    """Статистика партнера для его личной страницы"""
    users_chart: List[ChartDataPoint] = Field(..., description="Регистрации по реф.коду за 30 дней")
    payments_chart: List[ChartDataPoint] = Field(..., description="Платежи рефералов за 30 дней")
