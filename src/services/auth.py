from datetime import datetime, timezone
from fastapi import Response, Request, HTTPException
from schemas.admins import AdminLoginSchema, AdminPublicSchema
from utils.repository import AbstractRepository
from config import security
import bcrypt
from models.admins import AdminRole

class AuthService:
    """Сервис для работы с авторизацией админов"""

    def __init__(self, admins_repo: AbstractRepository):
        self.admins_repo: AbstractRepository = admins_repo()

    async def login(self, login_data: AdminLoginSchema):
        """Аутентификация администратора"""
        # Ищем админа по username
        admin = await self.admins_repo.find_by_field("username", login_data.username)
        
        if not admin:
            return None
        
        # Проверяем пароль
        if not bcrypt.checkpw(login_data.password.encode('utf-8'), admin.hashed_password.encode('utf-8')):
            return None
        
        # Обновляем время последнего входа
        await self.admins_repo.update_one(admin.id, {"last_login_at": datetime.now(timezone.utc)})
        
        return admin

    def create_tokens(self, admin_id: int, role: AdminRole, access_expiry: int = 86400, refresh_expiry: int = 2592000):
        """Создание access и refresh токенов с кастомным временем истечения
        
        Args:
            admin_id: ID администратора
            role: Роль администратора
            access_expiry: Время жизни access токена в секундах (по умолчанию 1 день)
            refresh_expiry: Время жизни refresh токена в секундах (по умолчанию 30 дней)
        """
        # Получаем текущее время в UTC
        current_time = datetime.now(timezone.utc)
        
        # Вычисляем время истечения токенов
        access_expiry_time = current_time.timestamp() + access_expiry
        refresh_expiry_time = current_time.timestamp() + refresh_expiry
        
        access_token = security.create_access_token(
            uid=str(admin_id),
            expiry=int(access_expiry_time),
            audience=role.value,
        )
        refresh_token = security.create_refresh_token(
            uid=str(admin_id),
            expiry=int(refresh_expiry_time),
            audience=role.value,
        )
        
        return access_token, refresh_token

    async def refresh_access_token(self, admin_id: int, role: AdminRole, access_expiry: int = 86400):
        """Обновление access токена
        
        Args:
            admin_id: ID администратора
            access_expiry: Время жизни access токена в секундах (по умолчанию 1 день)
        """
        # Получаем текущее время в UTC
        current_time = datetime.now(timezone.utc)
        
        # Вычисляем время истечения токена
        access_expiry_time = current_time.timestamp() + access_expiry

        access_token = security.create_access_token(
            uid=str(admin_id),
            expiry=int(access_expiry_time),
            audience=role.value,
        )
        
        return access_token

    def set_refresh_token_cookie(self, response: Response, refresh_token: str):
        """Установка refresh token в httpOnly cookie"""
        
        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            httponly=True,
            max_age=2592000,  # 30 дней
            samesite="lax",
            secure=False  # Поставь True на проде с HTTPS
        )

    def remove_refresh_token_cookie(self, response: Response):
        """Удаление refresh token из cookie"""
        response.delete_cookie(
            key="refresh_token",
            httponly=True,
            samesite="lax",
            secure=False  # Поставь True на проде с HTTPS
        )

    async def validate_refresh_token(self, request: Request):
        """Валидация refresh token из cookie"""
        try:
            # Используем правильный метод authx для проверки refresh token
            refresh_payload = await security.refresh_token_required(request)
            return refresh_payload.uid, refresh_payload.sub
        except Exception as e:
            raise HTTPException(status_code=401, detail=f"Недействительный refresh token: {str(e)}")

    def create_admin_public_schema(self, admin):
        """Создание публичной схемы администратора"""
        return AdminPublicSchema(
            id=admin.id,
            username=admin.username,
            email=admin.email,
            first_name=admin.first_name,
            last_name=admin.last_name,
            bio=admin.bio,
            role=admin.role,
            created_at=admin.created_at,
            updated_at=admin.updated_at,
            last_login_at=admin.last_login_at
        ) 