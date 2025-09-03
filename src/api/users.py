from fastapi import APIRouter, HTTPException, Depends

from schemas.users import UserCreateSchema, BindPartnerRequestSchema
from schemas.payments import SubscriptionExtendRequest
from services.users import UsersService
from api.dependencies import users_service, bot_auth_required
from services.admins import AdminsService
from api.dependencies import admins_service

router = APIRouter(
    prefix="/users", tags=["users"]
)

@router.post("/", dependencies=[Depends(bot_auth_required)])
async def add_user(
    user: UserCreateSchema,
    users_service: UsersService = Depends(users_service)
):
    user_id = await users_service.add_user(user)
    
    return {"user_id": user_id}


@router.get("/{telegram_user_id}", dependencies=[Depends(bot_auth_required)])
async def get_user_by_telegram_id(
    telegram_user_id: int, 
    users_service: UsersService = Depends(users_service)
):
    """Получить пользователя по Telegram User ID"""
    user = await users_service.get_user_by_telegram_id(telegram_user_id)
    
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    
    return user


@router.post("/{telegram_user_id}/extend", dependencies=[Depends(bot_auth_required)])
async def extend_user_subscription(
    telegram_user_id: int, 
    subscription_request: SubscriptionExtendRequest, 
    users_service: UsersService = Depends(users_service)
):
    """Продлить подписку пользователя с проверкой платежа"""
    
    result = await users_service.extend_subscription_with_payment_validation(
        telegram_user_id, 
        subscription_request.telegram_payment_id, 
        subscription_request.days
    )
    
    if not result:
        raise HTTPException(status_code=400, detail="Недействительный платеж или пользователь не найден")
    
    return {"message": f"Подписка пользователя {telegram_user_id} продлена на {subscription_request.days} дней"}


@router.post("/{telegram_user_id}/bind-partner", dependencies=[Depends(bot_auth_required)])
async def bind_user_partner(
    telegram_user_id: int,
    body: BindPartnerRequestSchema,
    users_service: UsersService = Depends(users_service),
    admins_service: AdminsService = Depends(admins_service)
):
    """Привязать существующего пользователя к партнёру по реферальному коду"""
    user = await users_service.get_user_by_telegram_id(telegram_user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    partner = await admins_service.get_partner_by_referral_code(body.referral_code)
    if not partner:
        raise HTTPException(status_code=404, detail="Партнер с таким кодом не найден или неактивен")

    # Если уже привязан — не перезаписываем (можно поменять логику при желании)
    if getattr(user, "partner_id", None):
        return {"message": "Пользователь уже привязан к партнёру", "partner_id": user.partner_id}

    await users_service.users_repo.update_one(user.id, {"partner_id": partner.id})
    return {"message": "Партнёр привязан", "partner_id": partner.id}