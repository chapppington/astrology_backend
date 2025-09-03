from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

from models.payments import PaymentStatus

class PaymentCreateSchema(BaseModel):
    """Схема для создания платежа"""
    telegram_user_id: int = Field(..., description="Telegram User ID")
    telegram_payment_id: str = Field(..., description="Telegram Payment ID")
    amount: int = Field(..., gt=0, description="Сумма в звездах")
    currency: str = Field(default="RUB", description="Валюта")
    status: PaymentStatus = Field(default=PaymentStatus.PENDING, description="Статус платежа")
    description: Optional[str] = Field(None, description="Описание платежа")
    
    # Реферальная система
    partner_id: Optional[int] = Field(None, description="ID партнера, который привел пользователя")

class PaymentUpdateSchema(BaseModel):
    """Схема для обновления платежа"""
    status: PaymentStatus = Field(..., description="Статус платежа")
    telegram_provider_payment_charge_id: Optional[str] = Field(None, description="ID платежа от провайдера")
    telegram_order_info: Optional[str] = Field(None, description="Информация о заказе")
    error_message: Optional[str] = Field(None, description="Сообщение об ошибке")

class PaymentResponseSchema(BaseModel):
    """Схема для ответа с данными платежа"""
    id: int = Field(..., description="ID платежа")
    telegram_user_id: int = Field(..., description="Telegram User ID")
    telegram_payment_id: str = Field(..., description="Telegram Payment ID")
    amount: int = Field(..., description="Сумма в звездах")
    currency: str = Field(..., description="Валюта")
    status: PaymentStatus = Field(..., description="Статус платежа")
    description: Optional[str] = Field(None, description="Описание платежа")
    created_at: datetime = Field(..., description="Дата создания")
    updated_at: datetime = Field(..., description="Дата последнего обновления")
    completed_at: Optional[datetime] = Field(None, description="Дата завершения")
    used_for_subscription: bool = Field(..., description="Использован ли платеж для продления подписки")
    
    # Реферальная система
    partner_id: Optional[int] = Field(None, description="ID партнера, который привел пользователя")
    partner_commission_amount: int = Field(..., description="Сумма комиссии партнеру в звездах")

    class Config:
        from_attributes = True

class PaymentListResponseSchema(BaseModel):
    """Схема для списка платежей с пагинацией"""
    items: list[PaymentResponseSchema] = Field(..., description="Список платежей")
    total: int = Field(..., description="Общее количество платежей")
    page: int = Field(..., description="Текущая страница")
    page_size: int = Field(..., description="Размер страницы")
    pages: int = Field(..., description="Общее количество страниц")

class SubscriptionExtendRequest(BaseModel):
    """Схема для запроса продления подписки"""
    telegram_payment_id: str = Field(..., description="ID платежа от Telegram")
    days: int = Field(default=30, ge=1, le=365, description="Количество дней для продления")

class PaymentStatisticsSchema(BaseModel):
    """Схема для статистики платежей"""
    total_payments: int = Field(..., description="Общее количество платежей")
    completed_payments: int = Field(..., description="Количество завершенных платежей")
    pending_payments: int = Field(..., description="Количество ожидающих платежей")
    failed_payments: int = Field(..., description="Количество неудачных платежей")
    cancelled_payments: int = Field(..., description="Количество отмененных платежей")
    total_amount: int = Field(..., description="Общая сумма завершенных платежей")
    success_rate: float = Field(..., description="Процент успешных платежей") 