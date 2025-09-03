import logging
from fastapi import APIRouter, HTTPException, Depends

from services.payments import PaymentsService
from api.dependencies import payments_service, bot_auth_required

from schemas.payments import (
    PaymentCreateSchema, 
    PaymentResponseSchema,
    PaymentListResponseSchema
)

# Настройка логирования
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/payments", tags=["payments"])

@router.post("/premium", response_model=PaymentResponseSchema, dependencies=[Depends(bot_auth_required)])
async def create_premium_payment(
    payment_data: PaymentCreateSchema,
    payments_service: PaymentsService = Depends(payments_service)
):
    """Создать платеж для премиум подписки (только для бота)"""
    logger.info(f"Создание премиум платежа для пользователя {payment_data.telegram_user_id}")
    
    # Используем telegram_payment_id, переданный с бота
    logger.info(f"Получен ID платежа от бота: {payment_data.telegram_payment_id}")
    
    payment_id = await payments_service.create_payment(payment_data)
    logger.info(f"Платеж создан с ID: {payment_id}")
    
    payment = await payments_service.get_payment_by_id(payment_id)
    
    if not payment:
        logger.error(f"Платеж с ID {payment_id} не найден после создания")
        raise HTTPException(status_code=404, detail="Платеж не найден")
    
    logger.info(f"✅ Премиум платеж успешно создан: {payment}")
    return payment


@router.get("/{telegram_payment_id}", response_model=PaymentResponseSchema, dependencies=[Depends(bot_auth_required)])
async def get_payment_by_telegram_id(
    telegram_payment_id: str,
    payments_service: PaymentsService = Depends(payments_service)
):
    """Получить платеж по Telegram Payment ID"""
    payment = await payments_service.get_payment_by_telegram_id(telegram_payment_id)
    
    if not payment:
        raise HTTPException(status_code=404, detail="Платеж не найден")
    
    return payment


@router.get("/user/{telegram_user_id}", response_model=PaymentListResponseSchema, dependencies=[Depends(bot_auth_required)])
async def get_user_payments(
    telegram_user_id: int,
    page: int = 1,
    page_size: int = 10,
    payments_service: PaymentsService = Depends(payments_service)
):
    """Получить платежи пользователя"""
    payments = await payments_service.get_user_payments(telegram_user_id, page, page_size)
    return payments
