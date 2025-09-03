from typing import Optional
from decimal import Decimal
from datetime import datetime, timezone

from utils.repository import AbstractRepository
from services.finance import finance_service
from schemas.withdrawals import (
    WithdrawalRequestSchema,
    WithdrawalResponseSchema,
    WithdrawalUpdateSchema,
)
from models.payments import PaymentStatus
from models.admins import AdminRole
from models.withdrawals import WithdrawalStatus


class WithdrawalsService:
    def __init__(self, withdrawals_repo: AbstractRepository, payments_repo: AbstractRepository, admins_repo: AbstractRepository):
        self.withdrawals_repo: AbstractRepository = withdrawals_repo()
        self.payments_repo: AbstractRepository = payments_repo()
        self.admins_repo: AbstractRepository = admins_repo()

    async def _compute_partner_balance_in_stars(self, partner_id: int) -> int:
        """Возвращает доступный баланс партнера в звездах:
        сумма комиссий из завершенных платежей минус сумма заявок на вывод
        в статусах PENDING/PROCESSING/COMPLETED (резерв и выплаченные).
        """
        # 1) Сумма комиссий по завершенным платежам
        completed = await self.payments_repo.find_all(
            partner_id=partner_id,
            status=PaymentStatus.COMPLETED.value
        )
        total_commission = 0
        if completed:
            for p in completed:
                try:
                    total_commission += int(getattr(p, "partner_commission_amount", 0) or 0)
                except Exception:
                    continue

        # 2) Зарезервированные/выплаченные звезды по заявкам на вывод
        withdrawals = await self.withdrawals_repo.find_all(partner_id=partner_id)
        reserved_stars = 0
        if withdrawals:
            for w in withdrawals:
                if getattr(w, "status", None) in (
                    WithdrawalStatus.PENDING,
                    WithdrawalStatus.PROCESSING,
                    WithdrawalStatus.COMPLETED,
                ):
                    try:
                        reserved_stars += int(getattr(w, "stars_amount", 0) or 0)
                    except Exception:
                        continue

        available = total_commission - reserved_stars
        return max(int(available), 0)

    async def create_withdrawal(self, partner_id: int, payload: WithdrawalRequestSchema) -> WithdrawalResponseSchema:
        # Проверяем, что партнер существует и является партнером
        partner = await self.admins_repo.find_by_id(partner_id)
        if not partner:
            raise ValueError("Партнер не найден")
        
        # Проверяем роль - сравниваем с enum объектом
        if partner.role != AdminRole.PARTNER:
            raise ValueError("Указанный пользователь не является партнером")
        
        # Баланс партнера в звездах (динамический)
        balance_stars = await self._compute_partner_balance_in_stars(partner_id)
        if payload.stars_amount > balance_stars:
            raise ValueError("Недостаточно средств на балансе партнера")

        # Получаем курсы: TON/USDT и USDT/RUB (для информации), STARS/USDT фикс 0.013
        rates = await finance_service.get_finance_rates()
        ton_usdt = rates.ton.current_price if rates.ton else None
        stars_usdt = rates.stars.get("usd", 0.013)

        if not ton_usdt:
            raise ValueError("Не удалось получить курс TON/USDT")

        # Курс TON/звезда = STARS/USDT / TON/USDT
        ton_per_star = Decimal(str(stars_usdt)) / Decimal(str(ton_usdt))

        stars_amount = Decimal(payload.stars_amount)
        ton_amount = (stars_amount * ton_per_star).quantize(Decimal("0.000000001"))

        # Печатаем заглушку списания (вместо блокчейн отправки)
        print(
            f"[WITHDRAWAL] Partner #{partner_id}: -{payload.stars_amount} STARS -> {ton_amount} TON to {payload.ton_wallet_address}"
        )

        # Сохраняем заявку
        new_id = await self.withdrawals_repo.add_one({
            "partner_id": partner_id,
            "stars_amount": int(payload.stars_amount),
            "ton_stars_rate": float(ton_per_star),
            "ton_amount": float(ton_amount),
            "ton_wallet_address": payload.ton_wallet_address,
            "status": WithdrawalStatus.PENDING,
            "description": payload.description,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        })

        created = await self.withdrawals_repo.find_by_id(new_id)
        return created

    async def get_withdrawals_with_pagination(self, admin_id: int = None, page: int = 1, page_size: int = 10, status: Optional[str] = None):
        """Получить список выводов с пагинацией (для партнера — только свои, для админа — все).
        Поддерживает фильтр по статусу (строкой), например: PENDING/PROCESSING/COMPLETED/FAILED/CANCELLED
        """
        filters = {}
        if status:
            try:
                filters["status"] = WithdrawalStatus[status]
            except Exception:
                # некорректный статус игнорируем
                pass
        
        if admin_id is None:
            # Для админа - все выводы
            data = await self.withdrawals_repo.find_with_pagination(
                page=page, 
                page_size=page_size,
                **filters
            )
        else:
            # Получаем роль админа
            admin = await self.admins_repo.find_by_id(admin_id)
            if not admin:
                raise ValueError("Админ не найден")
            
            # Проверяем роль - сравниваем с enum объектом
            if admin.role == AdminRole.PARTNER:
                # Для партнера - только его выводы
                data = await self.withdrawals_repo.find_with_pagination(
                    page=page, 
                    page_size=page_size, 
                    partner_id=admin_id,
                    **filters
                )
            else:
                # Для админа - все выводы
                data = await self.withdrawals_repo.find_with_pagination(
                    page=page, 
                    page_size=page_size,
                    **filters
                )
        
        # Обогащаем данные именами партнеров
        if data and "items" in data:
            for withdrawal in data["items"]:
                if hasattr(withdrawal, "partner_id"):
                    partner = await self.admins_repo.find_by_id(withdrawal.partner_id)
                    if partner:
                        withdrawal.partner_name = f"{partner.first_name} {partner.last_name or ''}".strip()
                        withdrawal.partner_code = partner.partner_code
        
        return data

    async def cancel_withdrawal(self, withdrawal_id: int) -> WithdrawalResponseSchema:
        """Отменить заявку на вывод (только если статус PENDING)."""
        # Находим заявку
        withdrawal = await self.withdrawals_repo.find_by_id(withdrawal_id)
        if not withdrawal:
            raise ValueError("Заявка на вывод не найдена")

        # Разрешаем отмену только из статуса PENDING
        if getattr(withdrawal, "status", None) != WithdrawalStatus.PENDING:
            raise ValueError("Отменить можно только заявку в статусе PENDING")

        # Обновляем статус на CANCELLED
        await self.withdrawals_repo.update_one(
            withdrawal_id,
            {
                "status": WithdrawalStatus.CANCELLED,
                "updated_at": datetime.now(timezone.utc),
            },
        )

        # Возвращаем обновлённую запись
        updated = await self.withdrawals_repo.find_by_id(withdrawal_id)
        return updated

    async def update_withdrawal(self, withdrawal_id: int, payload: WithdrawalUpdateSchema) -> WithdrawalResponseSchema:
        """Обновить заявку на вывод: статус, tx hash, описание/ошибку.
        Проставляет processed_at/completed_at в зависимости от статуса.
        """
        # Найти запись
        withdrawal = await self.withdrawals_repo.find_by_id(withdrawal_id)
        if not withdrawal:
            raise ValueError("Заявка на вывод не найдена")

        update_data: dict = {
            "status": payload.status,
            "updated_at": datetime.now(timezone.utc),
        }

        # Поля по желанию
        if payload.description is not None:
            update_data["description"] = payload.description
        if payload.error_message is not None:
            update_data["error_message"] = payload.error_message
        if payload.ton_transaction_hash is not None:
            update_data["ton_transaction_hash"] = payload.ton_transaction_hash

        # Временные метки по статусам
        if payload.status == WithdrawalStatus.PROCESSING and getattr(withdrawal, "processed_at", None) is None:
            update_data["processed_at"] = datetime.now(timezone.utc)

        if payload.status == WithdrawalStatus.COMPLETED:
            update_data["completed_at"] = datetime.now(timezone.utc)
            # При успешном завершении желательно иметь tx hash
            if not update_data.get("ton_transaction_hash") and not getattr(withdrawal, "ton_transaction_hash", None):
                raise ValueError("Для статуса COMPLETED необходимо указать ton_transaction_hash")

        # Обновить запись
        await self.withdrawals_repo.update_one(withdrawal_id, update_data)
        updated = await self.withdrawals_repo.find_by_id(withdrawal_id)
        return updated
