from sqlalchemy import Enum, String, DateTime, Integer, BigInteger, Column, Text, Boolean, ForeignKey
from sqlalchemy.sql import func
import enum

from database.postgres import Base

class PaymentStatus(enum.Enum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"

class Payment(Base):
    __tablename__ = "payments"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    telegram_user_id = Column(BigInteger, nullable=False)
    telegram_payment_id = Column(String(255), unique=True, nullable=False)
    amount = Column(Integer, nullable=False)  # Сумма в копейках
    currency = Column(String(3), default="RUB", nullable=False)
    status = Column(Enum(PaymentStatus), default=PaymentStatus.PENDING, nullable=False)
    
    # Данные от Telegram
    telegram_invoice_payload = Column(Text, nullable=True)
    telegram_provider_payment_charge_id = Column(String(255), nullable=True)
    telegram_order_info = Column(Text, nullable=True)
    
    # Дополнительные данные
    description = Column(String(500), nullable=True)
    error_message = Column(Text, nullable=True)
    
    # Временные метки
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Защита от повторного использования
    used_for_subscription = Column(Boolean, default=False, nullable=False)
    
    # Реферальная система
    partner_id = Column(Integer, ForeignKey("admins.id"), nullable=True)  # ID партнера, который привел пользователя
    partner_commission_amount = Column(Integer, default=0, nullable=True)  # Сумма комиссии партнеру в звездах (может быть NULL для старых записей)

    def to_read_model(self):
        """Конвертирует SQLAlchemy модель в Pydantic схему для чтения"""
        from schemas.payments import PaymentResponseSchema
        
        return PaymentResponseSchema(
            id=self.id,
            telegram_user_id=self.telegram_user_id,
            telegram_payment_id=self.telegram_payment_id,
            amount=self.amount,
            currency=self.currency,
            status=self.status,
            description=self.description,
            created_at=self.created_at,
            updated_at=self.updated_at,
            completed_at=self.completed_at,
            used_for_subscription=self.used_for_subscription,
            partner_id=self.partner_id,
            partner_commission_amount=self.partner_commission_amount or 0
        ) 