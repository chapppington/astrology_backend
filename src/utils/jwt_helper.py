import jwt
from fastapi import HTTPException, Request
from config import auth_settings
from models.admins import AdminRole


def decode_access_token(request: Request) -> dict:
    """Декодирует access token из куки"""
    access_token = request.cookies.get("access_token")
    if not access_token:
        raise HTTPException(status_code=401, detail="Токен не найден")
    
    try:
        decoded = jwt.decode(
            access_token, 
            auth_settings.JWT_SECRET_KEY, 
            algorithms=["HS256"],
            options={"verify_aud": False}
        )
        
        # Проверяем тип токена
        if decoded.get("type") != "access":
            raise HTTPException(status_code=401, detail="Неверный тип токена")
        
        return decoded
    except Exception as e:
        raise HTTPException(status_code=401, detail="Недействительный токен")


def decode_refresh_token(request: Request) -> dict:
    """Декодирует refresh token из куки"""
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise HTTPException(status_code=401, detail="Refresh token не найден")
    
    try:
        decoded = jwt.decode(
            refresh_token, 
            auth_settings.JWT_SECRET_KEY, 
            algorithms=["HS256"],
            options={"verify_aud": False}
        )
        
        # Проверяем тип токена
        if decoded.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Неверный тип токена")
        
        return decoded
    except Exception as e:
        raise HTTPException(status_code=401, detail="Недействительный refresh token")


def get_admin_id_from_token(request: Request) -> int:
    """Получает admin_id из access token"""
    decoded = decode_access_token(request)
    return int(decoded.get("sub"))


def get_role_from_token(request: Request) -> AdminRole:
    """Получает роль из access token"""
    decoded = decode_access_token(request)
    audience = decoded.get("aud")
    if not audience:
        raise HTTPException(status_code=401, detail="Роль не указана в токене")
    
    try:
        return AdminRole(audience)
    except Exception:
        raise HTTPException(status_code=403, detail="Неизвестная роль в токене")
