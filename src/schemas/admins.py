from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from typing import Optional, TYPE_CHECKING
from decimal import Decimal
from models.admins import AdminRole

class RefreshForm(BaseModel):
    refresh_token: str

class AdminLoginSchema(BaseModel):
    """Схема для входа администратора"""
    username: str = Field(..., min_length=1, max_length=256, description="Имя пользователя")
    password: str = Field(..., min_length=8, description="Пароль")

    @field_validator('username')
    @classmethod
    def validate_username(cls, v):
        if not v.strip():
            raise ValueError('Имя пользователя не может быть пустым')
        return v.strip()

    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        if not v.strip():
            raise ValueError('Пароль не может быть пустым')
        if len(v) < 8:
            raise ValueError('Пароль должен содержать минимум 8 символов')
        return v


class PartnerCreateSchema(BaseModel):
    """Схема для создания партнера"""
    username: str = Field(..., min_length=1, max_length=256, description="Имя пользователя")
    email: str = Field(..., description="Email")
    password: str = Field(..., min_length=8, description="Пароль")
    first_name: str = Field(..., min_length=1, max_length=256, description="Имя")
    last_name: Optional[str] = Field(None, max_length=256, description="Фамилия")
    bio: Optional[str] = Field(None, description="Биография")
    partner_code: str = Field(..., min_length=3, max_length=50, description="Уникальный код партнера")
    commission_rate: Optional[Decimal] = Field(None, ge=0, le=100, description="Процент комиссии (0-100)")
    ton_wallet_address: Optional[str] = Field(None, min_length=48, max_length=255, description="Адрес TON кошелька для выплат")

    @field_validator('username')
    @classmethod
    def validate_username(cls, v):
        if not v.strip():
            raise ValueError('Имя пользователя не может быть пустым')
        return v.strip()

    @field_validator('email')
    @classmethod
    def validate_email(cls, v):
        if not v.strip():
            raise ValueError('Email не может быть пустым')
        return v.strip().lower()

    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        if not v.strip():
            raise ValueError('Пароль не может быть пустым')
        if len(v) < 8:
            raise ValueError('Пароль должен содержать минимум 8 символов')
        return v

    @field_validator('ton_wallet_address')
    @classmethod
    def validate_ton_wallet(cls, v):
        if v is not None:
            if not v.strip():
                raise ValueError('Адрес кошелька не может быть пустым')
            if not (v.startswith('UQ') or v.startswith('EQ')):
                raise ValueError('Неверный формат адреса TON кошелька')
            return v.strip()
        return v


class PartnerUpdateSchema(BaseModel):
    """Схема для обновления партнера"""
    username: Optional[str] = Field(None, min_length=1, max_length=256, description="Имя пользователя")
    email: Optional[str] = Field(None, description="Email")
    first_name: Optional[str] = Field(None, min_length=1, max_length=256, description="Имя")
    last_name: Optional[str] = Field(None, max_length=256, description="Фамилия")
    bio: Optional[str] = Field(None, description="Биография")
    partner_code: Optional[str] = Field(None, min_length=3, max_length=50, description="Уникальный код партнера")
    commission_rate: Optional[Decimal] = Field(None, ge=0, le=100, description="Процент комиссии (0-100)")
    is_active: Optional[bool] = Field(None, description="Активен ли партнер")
    ton_wallet_address: Optional[str] = Field(None, min_length=48, max_length=255, description="Адрес TON кошелька для выплат")

    @field_validator('ton_wallet_address')
    @classmethod
    def validate_ton_wallet(cls, v):
        if v is not None:
            if not v.strip():
                raise ValueError('Адрес кошелька не может быть пустым')
            if not (v.startswith('UQ') or v.startswith('EQ')):
                raise ValueError('Неверный формат адреса TON кошелька')
            return v.strip()
        return v


class AdminResponseSchema(BaseModel):
    """Схема ответа для администратора"""
    id: int
    username: str
    email: str
    first_name: str
    last_name: Optional[str] = None
    bio: Optional[str] = None
    role: AdminRole
    hashed_password: str
    # Поля для партнеров
    partner_code: Optional[str] = None
    commission_rate: Optional[Decimal] = None
    is_active: Optional[bool] = None
    ton_wallet_address: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    last_login_at: Optional[datetime] = None


class AdminPublicSchema(BaseModel):
    """
    Публичная схема администратора для фронта (без пароля)
    """
    id: int
    username: str
    email: str
    first_name: str
    last_name: Optional[str] = None
    bio: Optional[str] = None
    role: AdminRole
    # Поля для партнеров
    partner_code: Optional[str] = None
    commission_rate: Optional[Decimal] = None
    is_active: Optional[bool] = None
    ton_wallet_address: Optional[str] = None
    # Динамические метрики для партнёров
    total_referrals: Optional[int] = None
    total_earnings: Optional[float] = None
    referral_balance: Optional[float] = None
    created_at: datetime
    updated_at: datetime
    last_login_at: Optional[datetime] = None


class PartnerListResponseSchema(BaseModel):
    """Схема для списка партнеров"""
    partners: list[AdminPublicSchema]
    total: int
    page: int
    page_size: int


class AdminLoginResponseSchema(BaseModel):
    access_token: str
    user: 'AdminPublicSchema'
