from datetime import datetime
from decimal import Decimal, ROUND_DOWN
from typing import Optional

from schemas.payments import PaymentCreateSchema, PaymentUpdateSchema
from models.payments import PaymentStatus
from models.admins import AdminRole
from utils.repository import AbstractRepository


class PaymentsService:

    def __init__(
        self,
        payments_repo: AbstractRepository,
        users_repo: Optional[AbstractRepository] = None,
        admins_repo: Optional[AbstractRepository] = None,
    ):
        self.payments_repo: AbstractRepository = payments_repo()
        # Доп. репозитории для автопривязки партнёра
        self.users_repo: Optional[AbstractRepository] = users_repo() if users_repo else None
        self.admins_repo: Optional[AbstractRepository] = admins_repo() if admins_repo else None

    async def _calculate_partner_commission(self, amount: int, partner_id: int) -> int:
        if not self.admins_repo:
            return 0
        partner = await self.admins_repo.find_by_id(partner_id)
        # Комиссию не начисляем, если партнёр не найден, не активен или не роль PARTNER
        if not partner or not getattr(partner, "is_active", False) or getattr(partner, "role", None) != AdminRole.PARTNER:
            return 0
        # commission_rate хранится как проценты (например, 15.00)
        rate = partner.commission_rate if partner.commission_rate is not None else 0
        try:
            rate_dec = Decimal(str(rate))
        except Exception:
            rate_dec = Decimal("0")
        if rate_dec <= 0:
            return 0
        # Рассчитываем комиссию и всегда округляем ВНИЗ (в пользу платформы)
        commission_dec = (Decimal(amount) * rate_dec / Decimal(100))
        commission_int = int(commission_dec.to_integral_value(rounding=ROUND_DOWN))
        if commission_int < 0:
            commission_int = 0
        return commission_int

    async def create_payment(self, payment: PaymentCreateSchema) -> int:
        """Создать новый платеж. Автопривязка к партнёру по пользователю и расчёт комиссии."""
        payment_dict = payment.model_dump()
        # Приводим enum к строке
        if "status" in payment_dict:
            payment_dict["status"] = payment_dict["status"].value

        # Если возможно, автопривязать платеж к партнёру пользователя
        if self.users_repo:
            user = await self.users_repo.find_by_field(
                "telegram_user_id", payment.telegram_user_id
            )
            if user and getattr(user, "partner_id", None):
                payment_dict["partner_id"] = user.partner_id
                # Рассчитать комиссию партнёру (вернёт 0 если партнёр неактивен/не найден/не PARTNER)
                commission = await self._calculate_partner_commission(
                    amount=payment.amount, partner_id=user.partner_id
                )
                payment_dict["partner_commission_amount"] = commission
            else:
                payment_dict.setdefault("partner_commission_amount", 0)
        else:
            payment_dict.setdefault("partner_commission_amount", 0)

        payment_id = await self.payments_repo.add_one(payment_dict)
        return payment_id

    async def get_payment_by_telegram_id(self, telegram_payment_id: str):
        """Получить платеж по Telegram Payment ID"""
        return await self.payments_repo.find_by_field("telegram_payment_id", telegram_payment_id)

    async def get_payment_by_id(self, payment_id: str):
        """Получить платеж по ID"""
        return await self.payments_repo.find_by_id(payment_id)

    async def get_user_payments(self, telegram_user_id: int, page: int = 1, page_size: int = 10):
        """Получить платежи пользователя с пагинацией"""
        return await self.payments_repo.find_with_pagination(
            page=page,
            page_size=page_size,
            telegram_user_id=telegram_user_id,
        )

    async def update_payment_status(self, telegram_payment_id: str, payment_data: PaymentUpdateSchema):
        """Обновить статус платежа"""
        # Сначала найдем платеж
        payment = await self.get_payment_by_telegram_id(telegram_payment_id)
        if not payment:
            return None

        # Подготавливаем данные для обновления
        update_data = {
            "status": payment_data.status.value,
            "updated_at": datetime.utcnow(),
        }

        if payment_data.telegram_provider_payment_charge_id:
            update_data["telegram_provider_payment_charge_id"] = (
                payment_data.telegram_provider_payment_charge_id
            )

        if payment_data.telegram_order_info:
            update_data["telegram_order_info"] = payment_data.telegram_order_info

        if payment_data.error_message:
            update_data["error_message"] = payment_data.error_message

        # Если платеж завершен, устанавливаем completed_at
        if payment_data.status == PaymentStatus.COMPLETED:
            update_data["completed_at"] = datetime.utcnow()

        return await self.payments_repo.update_one(payment["id"], update_data)

    async def get_completed_payments_count(self, telegram_user_id: int) -> int:
        """Получить количество завершенных платежей пользователя"""
        return await self.payments_repo.count(
            telegram_user_id=telegram_user_id, status=PaymentStatus.COMPLETED.value
        )

    async def payment_exists(self, telegram_payment_id: str) -> bool:
        """Проверить существование платежа по Telegram Payment ID"""
        return await self.payments_repo.exists(telegram_payment_id=telegram_payment_id)

    async def validate_payment_for_subscription(
        self, telegram_payment_id: str, telegram_user_id: int
    ) -> bool:
        """Проверить, что платеж валиден для продления подписки"""
        payment = await self.get_payment_by_telegram_id(telegram_payment_id)

        if not payment:
            return False

        # Проверяем, что платеж принадлежит этому пользователю
        if payment.telegram_user_id != telegram_user_id:
            return False

        # Проверяем, что платеж завершен
        if payment.status != PaymentStatus.COMPLETED:
            return False

        # Проверяем, что платеж еще не использован для подписки
        if payment.used_for_subscription:
            return False

        return True

    async def mark_payment_as_used(self, telegram_payment_id: str) -> bool:
        """Пометить платеж как использованный для подписки"""
        payment = await self.get_payment_by_telegram_id(telegram_payment_id)
        if not payment:
            return False

        update_data = {"used_for_subscription": True}
        result = await self.payments_repo.update_one(payment.id, update_data)
        return result is not None