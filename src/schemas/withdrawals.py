from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator
from decimal import Decimal

from models.withdrawals import WithdrawalStatus

class WithdrawalCreateSchema(BaseModel):
    """Схема для создания заявки на вывод"""
    partner_id: int = Field(..., description="ID партнера")
    stars_amount: int = Field(..., gt=0, description="Сумма к выводу в звездах")
    ton_wallet_address: str = Field(..., min_length=48, max_length=255, description="Адрес кошелька TON")
    description: Optional[str] = Field(None, max_length=500, description="Описание вывода")

    @field_validator('ton_wallet_address')
    @classmethod
    def validate_ton_wallet(cls, v):
        if not v.strip():
            raise ValueError('Адрес кошелька не может быть пустым')
        # Простая проверка формата TON адреса (начинается с UQ или EQ)
        if not (v.startswith('UQ') or v.startswith('EQ')):
            raise ValueError('Неверный формат адреса TON кошелька')
        return v.strip()

    @field_validator('stars_amount')
    @classmethod
    def validate_stars_amount(cls, v):
        if v <= 0:
            raise ValueError('Сумма должна быть больше 0')
        return v


class WithdrawalUpdateSchema(BaseModel):
    """Схема для обновления заявки на вывод (для админов)"""
    status: WithdrawalStatus = Field(..., description="Новый статус заявки")
    ton_transaction_hash: Optional[str] = Field(None, description="Хеш транзакции TON")
    error_message: Optional[str] = Field(None, description="Сообщение об ошибке")
    description: Optional[str] = Field(None, max_length=500, description="Описание")


class WithdrawalResponseSchema(BaseModel):
    """Схема для ответа с данными заявки на вывод"""
    id: int = Field(..., description="ID заявки на вывод")
    partner_id: int = Field(..., description="ID партнера")
    partner_name: Optional[str] = Field(None, description="Имя и фамилия партнера")
    partner_code: Optional[str] = Field(None, description="Код партнера")
    stars_amount: int = Field(..., description="Сумма к выводу в звездах")
    ton_stars_rate: float = Field(..., description="Курс TON/звезды на момент вывода")
    ton_amount: float = Field(..., description="Сумма к выводу в TON")
    ton_wallet_address: str = Field(..., description="Адрес кошелька TON")
    status: WithdrawalStatus = Field(..., description="Статус заявки")
    description: Optional[str] = Field(None, description="Описание")
    error_message: Optional[str] = Field(None, description="Сообщение об ошибке")
    ton_transaction_hash: Optional[str] = Field(None, description="Хеш транзакции TON")
    created_at: datetime = Field(..., description="Дата создания")
    updated_at: datetime = Field(..., description="Дата последнего обновления")
    processed_at: Optional[datetime] = Field(None, description="Дата обработки")
    completed_at: Optional[datetime] = Field(None, description="Дата завершения")

    class Config:
        from_attributes = True


class WithdrawalListResponseSchema(BaseModel):
    """Схема для списка заявок на вывод с пагинацией"""
    items: list[WithdrawalResponseSchema] = Field(..., description="Список заявок на вывод")
    total: int = Field(..., description="Общее количество заявок")
    page: int = Field(..., description="Текущая страница")
    page_size: int = Field(..., description="Размер страницы")
    pages: int = Field(..., description="Общее количество страниц")


class WithdrawalStatisticsSchema(BaseModel):
    """Схема для статистики выплат"""
    total_withdrawals: int = Field(..., description="Общее количество заявок на вывод")
    pending_withdrawals: int = Field(..., description="Количество ожидающих заявок")
    processing_withdrawals: int = Field(..., description="Количество обрабатываемых заявок")
    completed_withdrawals: int = Field(..., description="Количество завершенных заявок")
    failed_withdrawals: int = Field(..., description="Количество неудачных заявок")
    total_stars_withdrawn: int = Field(..., description="Общая сумма выведенных звезд")
    total_ton_withdrawn: float = Field(..., description="Общая сумма выведенных TON")


class TonRateSchema(BaseModel):
    """Схема для получения текущего курса TON/звезды"""
    ton_stars_rate: float = Field(..., description="Текущий курс TON/звезды")
    updated_at: datetime = Field(..., description="Время последнего обновления курса")
    source: str = Field(..., description="Источник курса (например, 'toncenter', 'manual')")


class WithdrawalRequestSchema(BaseModel):
    """Схема для запроса вывода средств партнером"""
    partner_id: int = Field(..., description="ID партнера для выплаты")
    stars_amount: int = Field(..., gt=0, description="Сумма к выводу в звездах")
    ton_wallet_address: str = Field(..., min_length=48, max_length=255, description="Адрес кошелька TON")
    description: Optional[str] = Field(None, max_length=500, description="Описание вывода")

    @field_validator('ton_wallet_address')
    @classmethod
    def validate_ton_wallet(cls, v):
        if not v.strip():
            raise ValueError('Адрес кошелька не может быть пустым')
        if not (v.startswith('UQ') or v.startswith('EQ')):
            raise ValueError('Неверный формат адреса TON кошелька')
        return v.strip()

    @field_validator('stars_amount')
    @classmethod
    def validate_stars_amount(cls, v):
        if v <= 0:
            raise ValueError('Сумма должна быть больше 0')
        return v
