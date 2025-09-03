from utils.repository import AbstractRepository
from typing import Optional
from datetime import datetime, timezone
from models.payments import PaymentStatus
from models.admins import AdminRole
from schemas.admins import PartnerCreateSchema, PartnerUpdateSchema, PartnerListResponseSchema
import bcrypt
import secrets
import string

class AdminsService:

    def __init__(self, users_repo: AbstractRepository, admins_repo: AbstractRepository, payments_repo: AbstractRepository, withdrawals_repo: AbstractRepository):
        self.users_repo: AbstractRepository = users_repo()
        self.admins_repo: AbstractRepository = admins_repo()
        self.payments_repo: AbstractRepository = payments_repo()
        self.withdrawals_repo: AbstractRepository = withdrawals_repo()

    async def get_all_users_with_pagination(self, page: int = 1, page_size: int = 10, search: Optional[str] = None, partner_id: Optional[int] = None):
        """Получить всех пользователей с пагинацией (только для админов/партнёров).
        Если указан partner_id — фильтруем пользователей этого партнёра.
        """
        if search and search.strip():
            term = search.strip()
            users_data = await self.users_repo.search_with_pagination(
                page=page,
                page_size=page_size,
                term=term,
                fields=["first_name", "username", "telegram_user_id"],
                base_filters={"partner_id": partner_id} if partner_id else None,
            )
            return users_data

        if partner_id:
            users_data = await self.users_repo.find_with_pagination(page=page, page_size=page_size, partner_id=partner_id)
        else:
            users_data = await self.users_repo.find_with_pagination(page=page, page_size=page_size)
        return users_data

    async def delete_user(self, telegram_user_id: int):
        """Удалить пользователя по telegram_user_id (только для админов)"""
        # Сначала находим пользователя по telegram_user_id
        user = await self.users_repo.find_by_field("telegram_user_id", telegram_user_id)
        if not user:
            return None
        
        # Удаляем пользователя по его ID
        deleted_id = await self.users_repo.delete_one(user.id)
        return deleted_id

    async def update_user(self, telegram_user_id: int, update_data: dict):
        """Полное обновление пользователя (только для админов)"""
        
        user = await self.users_repo.find_by_field("telegram_user_id", telegram_user_id)
        if not user:
            return None
        
        # Добавляем время обновления
        update_data["updated_at"] = datetime.now(timezone.utc)
        
        return await self.users_repo.update_one(user.id, update_data)

    async def get_admin_by_id(self, admin_id: int):
        """Получить администратора по ID"""
        admin = await self.admins_repo.find_by_id(admin_id)
        return admin

    # Методы для работы с платежами
    async def get_all_payments_with_pagination(self, page: int = 1, page_size: int = 10, search: Optional[str] = None, partner_id: Optional[int] = None):
        """Получить все платежи с пагинацией и поиском (только для админов). Поддерживает фильтр по partner_id"""
        if search and search.strip():
            base_filters = {"partner_id": partner_id} if partner_id else None
            return await self.payments_repo.search_with_pagination(
                page=page,
                page_size=page_size,
                term=search.strip(),
                fields=["telegram_user_id", "telegram_payment_id", "description", "status", "currency", "amount"],
                base_filters=base_filters,
            )
        # Без поиска — обычная пагинация с фильтром
        if partner_id:
            return await self.payments_repo.find_with_pagination(page=page, page_size=page_size, partner_id=partner_id)
        return await self.payments_repo.find_with_pagination(page=page, page_size=page_size)

    async def get_payments_by_user(self, telegram_user_id: int, page: int = 1, page_size: int = 10):
        """Получить платежи конкретного пользователя с пагинацией (только для админов)"""
        payments_data = await self.payments_repo.find_with_pagination(
            page=page, 
            page_size=page_size, 
            telegram_user_id=telegram_user_id
        )
        return payments_data

    async def get_payment_by_id(self, payment_id: int):
        """Получить платеж по ID (только для админов)"""
        return await self.payments_repo.find_by_id(payment_id)

    async def get_payment_by_telegram_id(self, telegram_payment_id: str):
        """Получить платеж по Telegram Payment ID (только для админов)"""
        return await self.payments_repo.find_by_field("telegram_payment_id", telegram_payment_id)

    async def get_payments_statistics(self):
        """Получить статистику по платежам (только для админов)"""
        
        # Общее количество платежей
        total_payments = await self.payments_repo.count()
        
        # Количество завершенных платежей
        completed_payments = await self.payments_repo.count(status=PaymentStatus.COMPLETED.value)
        
        # Количество ожидающих платежей
        pending_payments = await self.payments_repo.count(status=PaymentStatus.PENDING.value)
        
        # Количество неудачных платежей
        failed_payments = await self.payments_repo.count(status=PaymentStatus.FAILED.value)
        
        # Количество отмененных платежей
        cancelled_payments = await self.payments_repo.count(status=PaymentStatus.CANCELLED.value)
        
        # Общая сумма завершенных платежей
        completed_payments_data = await self.payments_repo.find_by_field("status", PaymentStatus.COMPLETED.value)
        total_amount = sum(payment.amount for payment in completed_payments_data) if completed_payments_data else 0
        
        return {
            "total_payments": total_payments,
            "completed_payments": completed_payments,
            "pending_payments": pending_payments,
            "failed_payments": failed_payments,
            "cancelled_payments": cancelled_payments,
            "total_amount": total_amount,
            "success_rate": (completed_payments / total_payments * 100) if total_payments > 0 else 0
        }

    # Методы для работы с партнерами
    def _generate_partner_code(self, length: int = 8) -> str:
        """Генерация уникального кода партнера"""
        alphabet = string.ascii_uppercase + string.digits
        return ''.join(secrets.choice(alphabet) for _ in range(length))

    async def _ensure_unique_partner_code(self, partner_code: str) -> str:
        """Проверка уникальности кода партнера и генерация нового при необходимости"""
        existing_partner = await self.admins_repo.find_by_field("partner_code", partner_code)
        if existing_partner:
            # Генерируем новый код
            new_code = self._generate_partner_code()
            return await self._ensure_unique_partner_code(new_code)
        return partner_code

    async def create_partner(self, partner_data: PartnerCreateSchema) -> dict:
        """Создание нового партнера"""
        
        # Проверяем уникальность username
        existing_user = await self.admins_repo.find_by_field("username", partner_data.username)
        if existing_user:
            raise ValueError("Пользователь с таким username уже существует")
        
        # Проверяем уникальность email
        existing_email = await self.admins_repo.find_by_field("email", partner_data.email)
        if existing_email:
            raise ValueError("Пользователь с таким email уже существует")
        
        # Проверяем уникальность partner_code
        partner_code = await self._ensure_unique_partner_code(partner_data.partner_code)
        
        # Хешируем пароль
        hashed_password = bcrypt.hashpw(partner_data.password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        # Создаем данные партнера
        partner_dict = {
            "username": partner_data.username,
            "email": partner_data.email,
            "hashed_password": hashed_password,
            "first_name": partner_data.first_name,
            "last_name": partner_data.last_name,
            "bio": partner_data.bio,
            "role": AdminRole.PARTNER,
            "partner_code": partner_code,
            "commission_rate": partner_data.commission_rate,
            "is_active": True,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc)
        }
        
        # Создаем партнера в базе данных
        partner_id = await self.admins_repo.add_one(partner_dict)
        
        # Получаем созданного партнера
        created_partner = await self.admins_repo.find_by_id(partner_id)
        
        return {
            "id": created_partner.id,
            "username": created_partner.username,
            "email": created_partner.email,
            "first_name": created_partner.first_name,
            "last_name": created_partner.last_name,
            "bio": created_partner.bio,
            "role": created_partner.role,
            "partner_code": created_partner.partner_code,
            "commission_rate": created_partner.commission_rate,
            "is_active": created_partner.is_active,
            "ton_wallet_address": getattr(created_partner, "ton_wallet_address", None),
            "created_at": created_partner.created_at,
            "updated_at": created_partner.updated_at,
            "last_login_at": created_partner.last_login_at
        }

    async def get_all_partners(self, page: int = 1, page_size: int = 10, search: Optional[str] = None) -> PartnerListResponseSchema:
        """Получить партнеров с пагинацией и поиском"""
        if search and search.strip():
            partners_data = await self.admins_repo.search_with_pagination(
                page=page,
                page_size=page_size,
                term=search.strip(),
                fields=["username", "email", "first_name", "last_name", "partner_code"],
                base_filters={"role": AdminRole.PARTNER},
            )
        else:
            partners_data = await self.admins_repo.find_with_pagination(
                page=page,
                page_size=page_size,
                role=AdminRole.PARTNER,
            )
        
        # Конвертируем в публичные схемы
        partners = []
        for partner in partners_data.get("items", []):
            # Динамически считаем количество рефералов
            referrals_count = await self.users_repo.count(partner_id=partner.id)
            # Динамически считаем общий заработок (сумма комиссий в завершённых платежах)
            partner_payments = await self.payments_repo.find_all(partner_id=partner.id, status=PaymentStatus.COMPLETED.value)
            total_earnings_raw = sum((getattr(p, "partner_commission_amount", 0) or 0) for p in partner_payments) if partner_payments else 0
            try:
                total_earnings = float(total_earnings_raw)
            except Exception:
                total_earnings = 0.0
            # Вычитаем выплаты PENDING/PROCESSING/COMPLETED
            reserved = 0
            partner_withdrawals = await self.withdrawals_repo.find_all(partner_id=partner.id)
            if partner_withdrawals:
                from models.withdrawals import WithdrawalStatus
                for w in partner_withdrawals:
                    if getattr(w, "status", None) in (
                        WithdrawalStatus.PENDING,
                        WithdrawalStatus.PROCESSING,
                        WithdrawalStatus.COMPLETED,
                    ):
                        try:
                            reserved += int(getattr(w, "stars_amount", 0) or 0)
                        except Exception:
                            continue
            referral_balance = float(max(total_earnings - reserved, 0))

            partners.append({
                "id": partner.id,
                "username": partner.username,
                "email": partner.email,
                "first_name": partner.first_name,
                "last_name": partner.last_name,
                "bio": partner.bio,
                "role": partner.role,
                "partner_code": partner.partner_code,
                "commission_rate": partner.commission_rate,
                "is_active": partner.is_active,
                "ton_wallet_address": getattr(partner, "ton_wallet_address", None),
                "total_referrals": int(referrals_count or 0),
                "total_earnings": float(total_earnings),
                "referral_balance": float(referral_balance),
                "created_at": partner.created_at,
                "updated_at": partner.updated_at,
                "last_login_at": partner.last_login_at
            })
        
        return PartnerListResponseSchema(
            partners=partners,
            total=partners_data.get("total", 0),
            page=page,
            page_size=page_size
        )

    async def get_partner_by_id(self, partner_id: int) -> Optional[dict]:
        """Получить партнера по ID"""
        
        partner = await self.admins_repo.find_by_id(partner_id)
        if not partner or partner.role != AdminRole.PARTNER:
            return None
        
        # Динамически считаем количество рефералов
        referrals_count = await self.users_repo.count(partner_id=partner.id)
        # Динамически считаем общий заработок по завершённым платежам
        partner_payments = await self.payments_repo.find_all(partner_id=partner.id, status=PaymentStatus.COMPLETED.value)
        total_earnings_raw = sum((getattr(p, "partner_commission_amount", 0) or 0) for p in partner_payments) if partner_payments else 0
        try:
            total_earnings = float(total_earnings_raw)
        except Exception:
            total_earnings = 0.0
        # Вычитаем выплаты PENDING/PROCESSING/COMPLETED
        reserved = 0
        partner_withdrawals = await self.withdrawals_repo.find_all(partner_id=partner.id)
        if partner_withdrawals:
            from models.withdrawals import WithdrawalStatus
            for w in partner_withdrawals:
                if getattr(w, "status", None) in (
                    WithdrawalStatus.PENDING,
                    WithdrawalStatus.PROCESSING,
                    WithdrawalStatus.COMPLETED,
                ):
                    try:
                        reserved += int(getattr(w, "stars_amount", 0) or 0)
                    except Exception:
                        continue
        referral_balance = float(max(total_earnings - reserved, 0))
        
        return {
            "id": partner.id,
            "username": partner.username,
            "email": partner.email,
            "first_name": partner.first_name,
            "last_name": partner.last_name,
            "bio": partner.bio,
            "role": partner.role,
            "partner_code": partner.partner_code,
            "commission_rate": partner.commission_rate,
            "is_active": partner.is_active,
            "ton_wallet_address": getattr(partner, "ton_wallet_address", None),
            "total_referrals": int(referrals_count or 0),
            "total_earnings": float(total_earnings),
            "referral_balance": float(referral_balance),
            "created_at": partner.created_at,
            "updated_at": partner.updated_at,
            "last_login_at": partner.last_login_at
        }

    async def update_partner(self, partner_id: int, update_data: PartnerUpdateSchema) -> Optional[dict]:
        """Обновить данные партнера (только для админов) - полный доступ"""
        
        partner = await self.admins_repo.find_by_id(partner_id)
        if not partner or partner.role != AdminRole.PARTNER:
            return None
        
        # Админы могут изменять все поля
        filtered_data = update_data.dict(exclude_unset=True)
        
        if not filtered_data:
            return await self.get_partner_by_id(partner_id)
        
        # Добавляем время обновления
        filtered_data["updated_at"] = datetime.now(timezone.utc)
        
        # Обновляем партнера
        await self.admins_repo.update_one(partner_id, filtered_data)
        
        # Возвращаем обновленные данные
        return await self.get_partner_by_id(partner_id)

    async def update_partner_limited(self, partner_id: int, update_data: dict) -> Optional[dict]:
        """Обновить данные партнера (только для партнера) - ограниченный доступ"""
        
        partner = await self.admins_repo.find_by_id(partner_id)
        if not partner or partner.role != AdminRole.PARTNER:
            return None
        
        # Партнер может изменять только ограниченный набор полей
        allowed_fields = ["first_name", "last_name", "ton_wallet_address"]
        filtered_data = {k: v for k, v in update_data.items() if k in allowed_fields}
        
        if not filtered_data:
            return await self.get_partner_by_id(partner_id)
        
        # Добавляем время обновления
        filtered_data["updated_at"] = datetime.now(timezone.utc)
        
        # Обновляем партнера
        await self.admins_repo.update_one(partner_id, filtered_data)
        
        # Возвращаем обновленные данные
        return await self.get_partner_by_id(partner_id)

    async def toggle_partner(self, partner_id: int) -> Optional[dict]:
        """Переключить активность партнёра (вкл/выкл)."""
        partner = await self.admins_repo.find_by_id(partner_id)
        if not partner or partner.role != AdminRole.PARTNER:
            return None
        new_status = not bool(partner.is_active)
        await self.admins_repo.update_one(partner_id, {
            "is_active": new_status,
            "updated_at": datetime.now(timezone.utc),
        })
        updated = await self.admins_repo.find_by_id(partner_id)
        return {
            "id": updated.id,
            "username": updated.username,
            "email": updated.email,
            "first_name": updated.first_name,
            "last_name": updated.last_name,
            "bio": updated.bio,
            "role": updated.role,
            "partner_code": updated.partner_code,
            "commission_rate": updated.commission_rate,
            "is_active": updated.is_active,
            "ton_wallet_address": getattr(updated, "ton_wallet_address", None),
            "created_at": updated.created_at,
            "updated_at": updated.updated_at,
            "last_login_at": updated.last_login_at,
        }

    async def get_partner_by_referral_code(self, referral_code: str) -> Optional[dict]:
        """Получить партнера по реферальному коду"""
        
        partner = await self.admins_repo.find_by_field("partner_code", referral_code)
        if not partner or partner.role != AdminRole.PARTNER:
            return None
        
        return partner
