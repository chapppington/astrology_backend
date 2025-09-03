from pydantic_settings import BaseSettings, SettingsConfigDict
from authx import AuthX, AuthXConfig
import os
from pathlib import Path

class PostgresSettings(BaseSettings):
    DB_HOST: str
    DB_PORT: int
    DB_USER: str
    DB_PASS: str
    DB_NAME: str

    @property
    def DATABASE_URL_asyncpg(self):
        # Для dev режима подключаемся к PostgreSQL в Docker через localhost
        if os.getenv("MODE", "dev") == "dev":
            # Dev режим - подключаемся к Docker PostgreSQL через localhost
            host = "localhost"
        else:
            # Prod режим - подключаемся к сервису postgres в Docker
            host = self.DB_HOST
        return f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASS}@{host}:{self.DB_PORT}/{self.DB_NAME}"
    
    # Загружаем .env файл только в dev режиме
    model_config = SettingsConfigDict(
        env_file=".env" if os.getenv("MODE", "dev") == "dev" else None,
        env_file_encoding='utf-8',
        case_sensitive=False,
        extra='ignore'
    )

class AuthSettings(BaseSettings):
    JWT_SECRET_KEY: str
    JWT_ACCESS_COOKIE_NAME: str = "access_token"
    JWT_REFRESH_COOKIE_NAME: str = "refresh_token"
    BOT_API_TOKEN: str  # Токен для аутентификации бота
    
    model_config = SettingsConfigDict(
        env_file=".env" if os.getenv("MODE", "dev") == "dev" else None,
        env_file_encoding='utf-8',
        case_sensitive=False,
        extra='ignore'  # Игнорируем лишние переменные
    )

# Создаем экземпляры настроек
postgres_settings = PostgresSettings()
auth_settings = AuthSettings()

# Проверяем, что .env файл загрузился
print(f"🔧 MODE: {os.getenv('MODE', 'dev')}")
print(f"📁 Current working directory: {os.getcwd()}")
print(f"🗄️  DB_HOST: {postgres_settings.DB_HOST}")
print(f"🔑 JWT_SECRET_KEY: {auth_settings.JWT_SECRET_KEY[:10]}...")
print(f"🤖 BOT_API_TOKEN: {auth_settings.BOT_API_TOKEN[:10] if auth_settings.BOT_API_TOKEN else 'NOT SET'}...")

authx_config = AuthXConfig()
authx_config.JWT_SECRET_KEY = auth_settings.JWT_SECRET_KEY
authx_config.JWT_ACCESS_COOKIE_NAME = auth_settings.JWT_ACCESS_COOKIE_NAME
authx_config.JWT_REFRESH_COOKIE_NAME = auth_settings.JWT_REFRESH_COOKIE_NAME

# Отключаем проверку expiration даты (leeway в секундах)
authx_config.JWT_DECODE_LEEWAY = 365 * 24 * 60 * 60  # 1 год

# Добавляем параметры для refresh токена и сроков жизни
# Для dev режима увеличиваем время жизни токена
if os.getenv("MODE", "dev") == "dev":
    authx_config.JWT_ACCESS_TOKEN_EXPIRES = 7 * 24 * 60 * 60  # 7 дней для dev
    authx_config.JWT_REFRESH_TOKEN_EXPIRES = 30 * 24 * 60 * 60  # 30 дней для dev
else:
    authx_config.JWT_ACCESS_TOKEN_EXPIRES = 86400  # 1 день для prod
    authx_config.JWT_REFRESH_TOKEN_EXPIRES = 2592000  # 30 дней для prod

# Настройки для работы с cookies и headers
authx_config.JWT_TOKEN_LOCATION = ["cookies"]
authx_config.JWT_COOKIE_CSRF_PROTECT = False  # Отключаем CSRF для упрощения
authx_config.JWT_COOKIE_SECURE = False  # Для dev режима
authx_config.JWT_COOKIE_SAMESITE = "lax"


security = AuthX(config=authx_config)
