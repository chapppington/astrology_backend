from sqlalchemy import String, DateTime, Text, Integer, Column, Enum, ForeignKey, Boolean, Numeric
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from database.postgres import Base

# Роль администратора
class AdminRole(enum.Enum):
    ADMIN = "ADMIN"
    PARTNER = "PARTNER"

class Admin(Base):
    __tablename__ = "admins"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Основная информация
    username = Column(String(256), unique=True, nullable=False)
    email = Column(String(256), unique=True, nullable=False)
    first_name = Column(String(256), nullable=False)
    last_name = Column(String(256), nullable=True)
    
    # Аутентификация
    hashed_password = Column(String(512), nullable=False)
    
    # Дополнительная информация
    bio = Column(Text, nullable=True)

    role = Column(Enum(AdminRole, name="adminrole"), default=AdminRole.ADMIN, nullable=False)
    
    # Поля для партнеров
    partner_code = Column(String(50), unique=True, nullable=True)  # Уникальный код партнера
    commission_rate = Column(Numeric(5, 2), nullable=True)  # Процент комиссии
    is_active = Column(Boolean, default=True, nullable=True)  # Активен ли партнер
    ton_wallet_address = Column(String(255), nullable=True)  # Адрес TON кошелька для выплат
    
    # Временные метки
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_login_at = Column(DateTime(timezone=True), nullable=True)

    def to_read_model(self):
        """Конвертирует SQLAlchemy модель в Pydantic схему для чтения"""
        from schemas.admins import AdminResponseSchema
        
        return AdminResponseSchema(
            id=self.id,
            username=self.username,
            email=self.email,
            first_name=self.first_name,
            last_name=self.last_name,
            bio=self.bio,
            role=self.role,
            hashed_password=self.hashed_password,
            # Поля для партнеров
            partner_code=self.partner_code,
            commission_rate=self.commission_rate,
            is_active=self.is_active,
            ton_wallet_address=self.ton_wallet_address,
            created_at=self.created_at,
            updated_at=self.updated_at,
            last_login_at=self.last_login_at
        )
