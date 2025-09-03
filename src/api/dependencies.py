from services.users import UsersService
from repositories.users import UsersRepository

from services.admins import AdminsService
from repositories.users import UsersRepository
from repositories.admins import AdminsRepository

from services.auth import AuthService
from repositories.admins import AdminsRepository

from services.payments import PaymentsService
from repositories.payments import PaymentsRepository

from services.statistics import StatisticsService
from repositories.users import UsersRepository
from repositories.payments import PaymentsRepository
from services.stories import StoriesService
from repositories.stories import StoriesRepository

from services.withdrawals import WithdrawalsService
from repositories.withdrawals import WithdrawalsRepository

from fastapi import Request, HTTPException, Header
from typing import Optional, Callable, Awaitable
from models.admins import AdminRole
from utils.jwt_helper import get_role_from_token, get_admin_id_from_token

from config import auth_settings

def users_service() -> UsersService:
    return UsersService(UsersRepository)

def admins_service() -> AdminsService:
    return AdminsService(UsersRepository, AdminsRepository, PaymentsRepository, WithdrawalsRepository)

def auth_service() -> AuthService:
    return AuthService(AdminsRepository)

def payments_service() -> PaymentsService:
    # Передаём репозитории пользователей и админов для автопривязки партнёра
    return PaymentsService(PaymentsRepository, UsersRepository, AdminsRepository)

def statistics_service() -> StatisticsService:
    return StatisticsService(UsersRepository, PaymentsRepository)

def stories_service() -> StoriesService:
    return StoriesService(StoriesRepository)

def withdrawals_service() -> WithdrawalsService:
    return WithdrawalsService(WithdrawalsRepository, PaymentsRepository, AdminsRepository)

async def bot_auth_required(x_bot_token: Optional[str] = Header(None)):
    """Зависимость для проверки токена бота"""
    if not x_bot_token:
        raise HTTPException(status_code=401, detail="Токен бота не предоставлен")
    
    if x_bot_token != auth_settings.BOT_API_TOKEN:
        raise HTTPException(status_code=403, detail="Неверный токен бота")
    
    return True

def get_current_admin_id(request: Request) -> int:
    """Зависимость для получения admin_id из токена"""
    return get_admin_id_from_token(request)

# Role-based access control for admin endpoints
def role_required(*allowed_roles: AdminRole) -> Callable[[Request], Awaitable[bool]]:
    async def _check_role(request: Request) -> bool:
        # Проверяем роль из токена
        token_role = get_role_from_token(request)
        
        if token_role not in allowed_roles:
            raise HTTPException(status_code=403, detail="Недостаточно прав")

        return True

    return _check_role

def admin_required() -> Callable[[Request], Awaitable[bool]]:
    return role_required(AdminRole.ADMIN)

def partner_required() -> Callable[[Request], Awaitable[bool]]:
    return role_required(AdminRole.PARTNER)

def admin_or_partner_required() -> Callable[[Request], Awaitable[bool]]:
    return role_required(AdminRole.ADMIN, AdminRole.PARTNER)
