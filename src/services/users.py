from schemas.users import UserCreateSchema
from utils.repository import AbstractRepository
from models.users import AccountStatus
from services.payments import PaymentsService
from repositories.payments import PaymentsRepository
from datetime import datetime, timedelta, timezone
import logging

class UsersService:

    def __init__(self, users_repo: AbstractRepository):
        self.users_repo: AbstractRepository = users_repo()

    async def add_user(self, user: UserCreateSchema):
        user_dict = user.model_dump()

        user_id = await self.users_repo.add_one(user_dict)

        return user_id

    async def get_user_by_telegram_id(self, telegram_user_id: int):
        """Получить пользователя по Telegram User ID"""
        return await self.users_repo.find_by_field("telegram_user_id", telegram_user_id)

    async def extend_subscription(self, telegram_user_id: int, days: int = 30):
        """Продлить подписку пользователя на указанное количество дней"""
        
        logger = logging.getLogger(__name__)
        
        user = await self.get_user_by_telegram_id(telegram_user_id)
        if not user:
            logger.error(f"User not found for telegram_user_id: {telegram_user_id}")
            return None
        
        now = datetime.now(timezone.utc)
        logger.info(f"Current time: {now}")
        logger.info(f"User subscription_end: {user.subscription_end}")
        
        # Если подписка уже активна, продлеваем от текущей даты окончания
        if user.subscription_end and user.subscription_end > now:
            new_end = user.subscription_end + timedelta(days=days)
            logger.info(f"Extending existing subscription. New end: {new_end}")
        else:
            # Если подписка неактивна, начинаем с сегодня
            new_end = now + timedelta(days=days)
            logger.info(f"Starting new subscription. New end: {new_end}")
        
        update_data = {
            "account_status": AccountStatus.PREMIUM,
            "subscription_start": now,
            "subscription_end": new_end
        }
        
        logger.info(f"Update data: {update_data}")
        
        try:
            result = await self.users_repo.update_one(user.id, update_data)
            logger.info(f"Subscription extended successfully. Result: {result}")
            return result
        except Exception as e:
            logger.error(f"Error extending subscription: {e}")
            raise

    async def extend_subscription_with_payment_validation(self, telegram_user_id: int, telegram_payment_id: str, days: int = 30):
        """Продлить подписку пользователя с проверкой платежа"""
        
        logger = logging.getLogger(__name__)
        
        # Проверяем платеж
        payments_service = PaymentsService(PaymentsRepository)
        is_valid_payment = await payments_service.validate_payment_for_subscription(telegram_payment_id, telegram_user_id)
        
        if not is_valid_payment:
            logger.error(f"Invalid payment for user {telegram_user_id}, payment_id: {telegram_payment_id}")
            return None
        
        # Продлеваем подписку
        result = await self.extend_subscription(telegram_user_id, days)
        
        if result:
            # Помечаем платеж как использованный
            await payments_service.mark_payment_as_used(telegram_payment_id)
            logger.info(f"Payment {telegram_payment_id} marked as used for subscription")
        
        return result