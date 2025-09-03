from fastapi import APIRouter, HTTPException, Depends, Response, Request
from fastapi.security import HTTPBearer

from schemas.admins import AdminLoginSchema, AdminLoginResponseSchema
from services.auth import AuthService
from api.dependencies import auth_service
from utils.jwt_helper import decode_refresh_token
from models.admins import AdminRole

router = APIRouter(
    prefix="/auth", tags=["auth"]
)

security_bearer = HTTPBearer()

@router.post("/login", response_model=AdminLoginResponseSchema)
async def login(
    login_data: AdminLoginSchema,
    response: Response,
    auth_service: AuthService = Depends(auth_service)
):
    """
    Логин администратора
    """
    admin = await auth_service.login(login_data)
    
    if not admin:
        raise HTTPException(status_code=401, detail="Неверные учетные данные")
    
    # Создаем JWT access и refresh токены через AuthService
    access_token, refresh_token = auth_service.create_tokens(admin.id, admin.role)

    # Устанавливаем refresh_token в httpOnly cookie
    auth_service.set_refresh_token_cookie(response, refresh_token)

    # Формируем user по публичной схеме
    admin_public = auth_service.create_admin_public_schema(admin)

    return {"access_token": access_token, "user": admin_public}


@router.post('/refresh')
async def refresh(
    request: Request, 
    auth_service: AuthService = Depends(auth_service)
):
    """
    Refresh endpoint - creates a new access token using a refresh token
    """
    try:
        # Декодируем refresh token
        decoded = decode_refresh_token(request)

        print(decoded)
        
        admin_id = int(decoded.get("sub"))
        payload_aud = decoded.get("aud")
        
        if not payload_aud:
            raise HTTPException(status_code=401, detail="Роль не указана в токене")
        access_token = await auth_service.refresh_access_token(admin_id, AdminRole(payload_aud))
        
        return {"access_token": access_token}
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))


@router.post("/logout")
async def logout(
    response: Response,
    auth_service: AuthService = Depends(auth_service)
):
    """
    Выход из системы - удаляет refresh token из cookie
    """
    # Удаляем refresh_token из cookie
    auth_service.remove_refresh_token_cookie(response)
    
    return {"message": "Успешный выход из системы"}
