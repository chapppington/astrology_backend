from sqlalchemy import Enum, String, DateTime, Integer, BigInteger, Column, Text, ForeignKey, Numeric
from sqlalchemy.sql import func
import enum

from database.postgres import Base

class WithdrawalStatus(enum.Enum):
    PENDING = "PENDING"      # Ожидает обработки
    PROCESSING = "PROCESSING" # В процессе обработки
    COMPLETED = "COMPLETED"   # Завершено успешно
    FAILED = "FAILED"         # Ошибка при обработке
    CANCELLED = "CANCELLED"   # Отменено

class Withdrawal(Base):
    __tablename__ = "withdrawals"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    partner_id = Column(Integer, ForeignKey("admins.id"), nullable=False)  # ID партнера
    
    # Суммы в звездах
    stars_amount = Column(Integer, nullable=False)  # Сумма к выводу в звездах
    
    # Курс конвертации на момент вывода
    ton_stars_rate = Column(Numeric(10, 6), nullable=False)  # Курс TON/звезды (например, 0.001234)
    
    # Сумма в TON
    ton_amount = Column(Numeric(20, 9), nullable=False)  # Сумма к выводу в TON (9 знаков после запятой)
    
    # Адрес кошелька TON
    ton_wallet_address = Column(String(255), nullable=False)  # Адрес кошелька TON для вывода
    
    # Статус
    status = Column(Enum(WithdrawalStatus), default=WithdrawalStatus.PENDING, nullable=False)
    
    # Описание
    description = Column(String(500), nullable=True)
    
    # Ошибка (если есть)
    error_message = Column(Text, nullable=True)
    
    # Хеш транзакции TON (после успешного вывода)
    ton_transaction_hash = Column(String(255), nullable=True)
    
    # Временные метки
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    processed_at = Column(DateTime(timezone=True), nullable=True)  # Когда была обработана заявка
    completed_at = Column(DateTime(timezone=True), nullable=True)  # Когда была завершена

    def to_read_model(self):
        """Конвертирует SQLAlchemy модель в Pydantic схему для чтения"""
        from schemas.withdrawals import WithdrawalResponseSchema
        
        return WithdrawalResponseSchema(
            id=self.id,
            partner_id=self.partner_id,
            stars_amount=self.stars_amount,
            ton_stars_rate=float(self.ton_stars_rate),
            ton_amount=float(self.ton_amount),
            ton_wallet_address=self.ton_wallet_address,
            status=self.status,
            description=self.description,
            error_message=self.error_message,
            ton_transaction_hash=self.ton_transaction_hash,
            created_at=self.created_at,
            updated_at=self.updated_at,
            processed_at=self.processed_at,
            completed_at=self.completed_at
        )
