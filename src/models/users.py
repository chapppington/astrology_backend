from sqlalchemy import Enum, String, DateTime, Text, Integer, BigInteger, Column, ForeignKey
from sqlalchemy.sql import func
import enum

from database.postgres import Base

class AccountStatus(enum.Enum):
    BASIC = "BASIC"
    PREMIUM = "PREMIUM"

class ZodiacSign(enum.Enum):
    ARIES = "ARIES"
    TAURUS = "TAURUS"
    GEMINI = "GEMINI"
    CANCER = "CANCER"
    LEO = "LEO"
    VIRGO = "VIRGO"
    LIBRA = "LIBRA"
    SCORPIO = "SCORPIO"
    SAGITTARIUS = "SAGITTARIUS"
    CAPRICORN = "CAPRICORN"
    AQUARIUS = "AQUARIUS"
    PISCES = "PISCES"


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    telegram_chat_id = Column(BigInteger, nullable=False)
    telegram_user_id = Column(BigInteger, unique=True, nullable=False)
    first_name = Column(String(256), nullable=False)
    last_name = Column(String(256), nullable=True)
    username = Column(String(256), nullable=True)
    account_status = Column(Enum(AccountStatus), default=AccountStatus.BASIC, nullable=False)
    
    # Данные рождения
    birth_date = Column(String(10), nullable=False)  # YYYY-MM-DD
    birth_time = Column(String(5), nullable=False)   # HH:MM
    birth_city = Column(String(256), nullable=False)
    birth_country = Column(String(2), nullable=False, default="RU")
    
    # Астрономические данные
    zodiac_sign = Column(Enum(ZodiacSign), nullable=True)
    matrix_of_cosmic_angles = Column(Text, nullable=True)
    
    # Временные метки
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Подписка
    subscription_start = Column(DateTime(timezone=True), nullable=True)
    subscription_end = Column(DateTime(timezone=True), nullable=True)
    
    # Реферальная система - пользователь привязан к партнеру
    partner_id = Column(Integer, ForeignKey("admins.id"), nullable=True)

    def to_read_model(self):
        """Конвертирует SQLAlchemy модель в Pydantic схему для чтения"""
        from schemas.users import UserResponseSchema
        
        return UserResponseSchema(
            id=self.id,
            telegram_chat_id=self.telegram_chat_id,
            telegram_user_id=self.telegram_user_id,
            first_name=self.first_name,
            last_name=self.last_name,
            username=self.username,
            account_status=self.account_status,
            birth_date=self.birth_date,
            birth_time=self.birth_time,
            birth_city=self.birth_city,
            birth_country=self.birth_country,
            zodiac_sign=self.zodiac_sign,
            matrix_of_cosmic_angles=self.matrix_of_cosmic_angles,
            created_at=self.created_at,
            updated_at=self.updated_at,
            subscription_start=self.subscription_start,
            subscription_end=self.subscription_end,
            partner_id=self.partner_id
        )
