from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator

from models.users import AccountStatus, ZodiacSign


class UserBaseSchema(BaseModel):
    """Базовая схема пользователя"""
    telegram_chat_id: int = Field(..., description="Telegram Chat ID")
    telegram_user_id: int = Field(..., description="Telegram User ID")
    first_name: str = Field(..., min_length=1, max_length=256, description="Имя пользователя")
    last_name: Optional[str] = Field(None, max_length=256, description="Фамилия пользователя")
    username: Optional[str] = Field(None, max_length=256, description="Username пользователя")
    
    # Данные рождения
    birth_date: str = Field(default_factory=lambda: date.today().strftime("%Y-%m-%d"), description="Дата рождения в формате YYYY-MM-DD")
    birth_time: str = Field(default_factory=lambda: datetime.now().strftime("%H:%M"), description="Время рождения в формате HH:MM")
    birth_city: str = Field(..., min_length=1, max_length=256, description="Город рождения")
    birth_country: str = Field(..., min_length=2, max_length=2, description="Код страны (RU, US, etc)")
    
    # Астрономические данные (опциональные)
    zodiac_sign: Optional[ZodiacSign] = Field(None, description="Знак зодиака")
    matrix_of_cosmic_angles: Optional[str] = Field(None, description="Матрица космических углов")
    
    # Реферальная система
    partner_id: Optional[int] = Field(None, description="ID партнера, который привел пользователя")

    @field_validator('first_name')
    @classmethod
    def validate_first_name(cls, v):
        if not v.strip():
            raise ValueError('Имя не может быть пустым')
        return v.strip()

    @field_validator('birth_city')
    @classmethod
    def validate_birth_city(cls, v):
        if not v.strip():
            raise ValueError('Город не может быть пустым')
        return v.strip()

    @field_validator('birth_date')
    @classmethod
    def validate_birth_date(cls, v):
        try:
            birth_date = datetime.strptime(v, "%Y-%m-%d").date()
            if birth_date > date.today():
                raise ValueError('Дата рождения не может быть в будущем')
            return v
        except ValueError:
            raise ValueError('Неверный формат даты. Используйте YYYY-MM-DD')

    @field_validator('birth_time')
    @classmethod
    def validate_birth_time(cls, v):
        try:
            datetime.strptime(v, "%H:%M")
            return v
        except ValueError:
            raise ValueError('Неверный формат времени. Используйте HH:MM')


class UserCreateSchema(BaseModel):
    """Схема для создания пользователя из Telegram Mini App (только базовые данные)"""
    telegram_chat_id: int = Field(..., description="Telegram Chat ID")
    telegram_user_id: int = Field(..., description="Telegram User ID")
    first_name: str = Field(..., min_length=1, max_length=256, description="Имя пользователя")
    last_name: Optional[str] = Field(None, max_length=256, description="Фамилия пользователя")
    username: Optional[str] = Field(None, max_length=256, description="Username пользователя")
    
    # Данные рождения
    birth_date: str = Field(default_factory=lambda: date.today().strftime("%Y-%m-%d"), description="Дата рождения в формате YYYY-MM-DD")
    birth_time: str = Field(default_factory=lambda: datetime.now().strftime("%H:%M"), description="Время рождения в формате HH:MM")
    birth_city: str = Field(..., min_length=1, max_length=256, description="Город рождения")
    birth_country: str = Field(default="RU", min_length=2, max_length=2, description="Код страны (RU, US, etc)")
    account_status: AccountStatus = Field(default=AccountStatus.BASIC, description="Статус аккаунта")
    
    # Реферальная система
    partner_id: Optional[int] = Field(None, description="ID партнера, который привел пользователя")

    @field_validator('first_name')
    @classmethod
    def validate_first_name(cls, v):
        if not v.strip():
            raise ValueError('Имя не может быть пустым')
        return v.strip()

    @field_validator('birth_city')
    @classmethod
    def validate_birth_city(cls, v):
        if not v.strip():
            raise ValueError('Город не может быть пустым')
        return v.strip()

    @field_validator('birth_date')
    @classmethod
    def validate_birth_date(cls, v):
        try:
            birth_date = datetime.strptime(v, "%Y-%m-%d").date()
            if birth_date > date.today():
                raise ValueError('Дата рождения не может быть в будущем')
            return v
        except ValueError:
            raise ValueError('Неверный формат даты. Используйте YYYY-MM-DD')

    @field_validator('birth_time')
    @classmethod
    def validate_birth_time(cls, v):
        try:
            datetime.strptime(v, "%H:%M")
            return v
        except ValueError:
            raise ValueError('Неверный формат времени. Используйте HH:MM')


class UserUpdateSchema(BaseModel):
    """Схема для обновления пользователя (все поля опциональны)"""
    telegram_chat_id: Optional[int] = Field(None, description="Telegram Chat ID")
    telegram_user_id: Optional[int] = Field(None, description="Telegram User ID")
    first_name: Optional[str] = Field(None, min_length=1, max_length=256, description="Имя пользователя")
    last_name: Optional[str] = Field(None, max_length=256, description="Фамилия пользователя")
    username: Optional[str] = Field(None, max_length=256, description="Username пользователя")
    account_status: Optional[AccountStatus] = Field(None, description="Статус аккаунта")
    
    # Данные рождения
    birth_date: Optional[str] = Field(None, description="Дата рождения в формате YYYY-MM-DD")
    birth_time: Optional[str] = Field(None, description="Время рождения в формате HH:MM")
    birth_city: Optional[str] = Field(None, min_length=1, max_length=256, description="Город рождения")
    birth_country: Optional[str] = Field(None, min_length=2, max_length=2, description="Код страны (RU, US, etc)")
    
    # Астрономические данные
    zodiac_sign: Optional[ZodiacSign] = Field(None, description="Знак зодиака")
    matrix_of_cosmic_angles: Optional[str] = Field(None, description="Матрица космических углов")
    
    # Подписка
    subscription_start: Optional[datetime] = Field(None, description="Дата начала подписки")
    subscription_end: Optional[datetime] = Field(None, description="Дата окончания подписки")
    
    # Реферальная система
    partner_id: Optional[int] = Field(None, description="ID партнера, который привел пользователя")
    

    @field_validator('first_name')
    @classmethod
    def validate_first_name(cls, v):
        if v is not None and not v.strip():
            raise ValueError('Имя не может быть пустым')
        return v.strip() if v else v

    @field_validator('birth_city')
    @classmethod
    def validate_birth_city(cls, v):
        if v is not None and not v.strip():
            raise ValueError('Город не может быть пустым')
        return v.strip() if v else v

    @field_validator('birth_date')
    @classmethod
    def validate_birth_date(cls, v):
        if v is not None:
            try:
                birth_date = datetime.strptime(v, "%Y-%m-%d").date()
                if birth_date > date.today():
                    raise ValueError('Дата рождения не может быть в будущем')
                return v
            except ValueError:
                raise ValueError('Неверный формат даты. Используйте YYYY-MM-DD')
        return v

    @field_validator('birth_time')
    @classmethod
    def validate_birth_time(cls, v):
        if v is not None:
            try:
                datetime.strptime(v, "%H:%M")
                return v
            except ValueError:
                raise ValueError('Неверный формат времени. Используйте HH:MM')
        return v


class UserResponseSchema(UserBaseSchema):
    """Схема для ответа с данными пользователя"""
    id: int = Field(..., description="ID пользователя")
    account_status: AccountStatus = Field(..., description="Статус аккаунта")
    created_at: datetime = Field(default_factory=datetime.now, description="Дата создания")
    updated_at: datetime = Field(default_factory=datetime.now, description="Дата последнего обновления")
    subscription_start: Optional[datetime] = Field(None, description="Дата начала подписки")
    subscription_end: Optional[datetime] = Field(None, description="Дата окончания подписки")

    class Config:
        from_attributes = True


class UserListResponseSchema(BaseModel):
    """Схема для списка пользователей с пагинацией"""
    items: list[UserResponseSchema] = Field(..., description="Список пользователей")
    total: int = Field(..., description="Общее количество пользователей")
    page: int = Field(..., description="Текущая страница")
    page_size: int = Field(..., description="Размер страницы")
    pages: int = Field(..., description="Общее количество страниц")


class UserStatisticsSchema(BaseModel):
    """Схема для статистики пользователей"""
    total_users: int = Field(..., description="Общее количество пользователей")
    premium_users: int = Field(..., description="Количество премиум пользователей")
    basic_users: int = Field(..., description="Количество базовых пользователей")


class BindPartnerRequestSchema(BaseModel):
    referral_code: str = Field(..., min_length=1, max_length=50, description="Реферальный код партнёра")
