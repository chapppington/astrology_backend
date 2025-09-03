from fastapi import APIRouter, HTTPException, Depends, Query, Request
from typing import Optional

from schemas.users import UserListResponseSchema, UserUpdateSchema
from schemas.admins import AdminPublicSchema, PartnerCreateSchema, PartnerUpdateSchema, PartnerListResponseSchema
from schemas.payments import PaymentListResponseSchema, PaymentResponseSchema, PaymentStatisticsSchema
from services.admins import AdminsService
from api.dependencies import admins_service, admin_required, partner_required, admin_or_partner_required, get_current_admin_id
from models.admins import AdminRole
from utils.jwt_helper import get_admin_id_from_token

router = APIRouter(
    prefix="/admin", tags=["admin"]
)

@router.get("/users", response_model=UserListResponseSchema, dependencies=[Depends(admin_or_partner_required())])
async def get_all_users(
    page: int = 1,
    page_size: int = 10,
    search: Optional[str] = Query(None, description="Поиск по имени, username или TG user id"),
    partner_id: Optional[int] = Query(None, description="Фильтр по ID партнёра"),
    admins_service: AdminsService = Depends(admins_service),
):
    """Получить всех пользователей с пагинацией (только для админов)"""
    users_data = await admins_service.get_all_users_with_pagination(page, page_size, search, partner_id)
    
    return users_data


@router.delete("/users/{telegram_user_id}", dependencies=[Depends(admin_required())])
async def delete_user(
    telegram_user_id: int, 
    admins_service: AdminsService = Depends(admins_service)
):
    """Удалить пользователя по telegram_user_id (только для админов)"""
    deleted_id = await admins_service.delete_user(telegram_user_id)
    
    if not deleted_id:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    
    return {"message": f"Пользователь с telegram_user_id {telegram_user_id} успешно удален"}


@router.put("/users/{telegram_user_id}", dependencies=[Depends(admin_required())])
async def update_user(
    telegram_user_id: int, 
    user_update: UserUpdateSchema, 
    admins_service: AdminsService = Depends(admins_service)
):
    """Полное обновление пользователя (только для админов)"""
    
    # Фильтруем только непустые поля для обновления
    update_data = {}
    for field, value in user_update.model_dump(exclude_unset=True).items():
        if value is not None:
            update_data[field] = value
    
    if not update_data:
        raise HTTPException(status_code=400, detail="Не указаны данные для обновления")
    
    result = await admins_service.update_user(telegram_user_id, update_data)
    
    if not result:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    
    return {"message": f"Пользователь {telegram_user_id} успешно обновлен"}


# Эндпоинты для работы с платежами
@router.get("/payments", response_model=PaymentListResponseSchema, dependencies=[Depends(admin_or_partner_required())])
async def get_all_payments(
    page: int = 1, 
    page_size: int = 10,
    search: Optional[str] = Query(None, description="Поиск по платежам: ID, описание, статус"), 
    partner_id: Optional[int] = Query(None, description="Фильтр по ID партнёра"),
    admins_service: AdminsService = Depends(admins_service),
):
    """Получить все платежи с пагинацией и поиском (только для админов)"""
    payments_data = await admins_service.get_all_payments_with_pagination(page, page_size, search, partner_id)
    
    return payments_data


@router.get("/payments/user/{telegram_user_id}", response_model=PaymentListResponseSchema, dependencies=[Depends(admin_required())])
async def get_user_payments(
    telegram_user_id: int,
    page: int = 1, 
    page_size: int = 10, 
    admins_service: AdminsService = Depends(admins_service),
):
    """Получить платежи конкретного пользователя с пагинацией (только для админов)"""
    payments_data = await admins_service.get_payments_by_user(telegram_user_id, page, page_size)
    
    return payments_data


@router.get("/payments/{payment_id}", response_model=PaymentResponseSchema, dependencies=[Depends(admin_required())])
async def get_payment_by_id(
    payment_id: int, 
    admins_service: AdminsService = Depends(admins_service)
):
    """Получить платеж по ID (только для админов)"""
    payment = await admins_service.get_payment_by_id(payment_id)
    
    if not payment:
        raise HTTPException(status_code=404, detail="Платеж не найден")
    
    return payment


@router.get("/payments/telegram/{telegram_payment_id}", response_model=PaymentResponseSchema, dependencies=[Depends(admin_required())])
async def get_payment_by_telegram_id(
    telegram_payment_id: str, 
    admins_service: AdminsService = Depends(admins_service)
):
    """Получить платеж по Telegram Payment ID (только для админов)"""
    payment = await admins_service.get_payment_by_telegram_id(telegram_payment_id)
    
    if not payment:
        raise HTTPException(status_code=404, detail="Платеж не найден")
    
    return payment


@router.get("/payments/statistics", response_model=PaymentStatisticsSchema, dependencies=[Depends(admin_required())])
async def get_payments_statistics(
    admins_service: AdminsService = Depends(admins_service)
):
    """Получить статистику по платежам (только для админов)"""
    statistics = await admins_service.get_payments_statistics()
    
    return statistics

@router.get("/profile", dependencies=[Depends(admin_or_partner_required())])
async def get_current_admin_profile(
    admin_id: int = Depends(get_current_admin_id),
    admins_service: AdminsService = Depends(admins_service)
):
    """Получить профиль текущего администратора (для партнёра — с динамическими метриками)"""
    
    admin = await admins_service.get_admin_by_id(admin_id)
    if not admin:
        raise HTTPException(status_code=404, detail="Администратор не найден")
    
    response = {
        "id": admin.id,
        "username": admin.username,
        "email": admin.email,
        "first_name": admin.first_name,
        "last_name": admin.last_name,
        "bio": admin.bio,
        "role": admin.role,
        "partner_code": getattr(admin, "partner_code", None),
        "commission_rate": getattr(admin, "commission_rate", None),
        "is_active": getattr(admin, "is_active", None),
        "ton_wallet_address": getattr(admin, "ton_wallet_address", None),
        "created_at": admin.created_at,
        "updated_at": admin.updated_at,
        "last_login_at": admin.last_login_at,
    }
    
    if getattr(admin, "role", None) == AdminRole.PARTNER:
        # Партнёру не показываем поле "bio"
        if "bio" in response:
            response.pop("bio", None)
        # Подмешиваем динамические метрики
        partner_data = await admins_service.get_partner_by_id(admin.id)
        if partner_data:
            response.update({
                "total_referrals": partner_data.get("total_referrals", 0),
                "total_earnings": partner_data.get("total_earnings", 0),
                "referral_balance": partner_data.get("referral_balance", 0),
            })
    
    return response

# Партнеры
@router.post("/partners", dependencies=[Depends(admin_required())])
async def create_partner(
    partner_data: PartnerCreateSchema,
    admins_service: AdminsService = Depends(admins_service)
):
    partner = await admins_service.create_partner(partner_data)
    return partner


@router.get("/partners", response_model=PartnerListResponseSchema, dependencies=[Depends(admin_required())])
async def get_all_partners(
    page: int = 1,
    page_size: int = 10,
    search: Optional[str] = Query(None, description="Поиск по логину, email, имени, фамилии, коду"),
    admins_service: AdminsService = Depends(admins_service)
):
    return await admins_service.get_all_partners(page, page_size, search)


@router.get("/partners/{partner_id}", dependencies=[Depends(admin_required())])
async def get_partner_by_id(
    partner_id: int,
    admins_service: AdminsService = Depends(admins_service)
):
    partner = await admins_service.get_partner_by_id(partner_id)
    if not partner:
        raise HTTPException(status_code=404, detail="Партнер не найден")
    return partner


@router.put("/partners/{partner_id}", dependencies=[Depends(admin_required())])
async def update_partner(
    partner_id: int,
    update_data: PartnerUpdateSchema,
    admins_service: AdminsService = Depends(admins_service)
):
    """Обновление партнера (только для админов) - полный доступ ко всем полям"""
    partner = await admins_service.update_partner(partner_id, update_data)
    if not partner:
        raise HTTPException(status_code=404, detail="Партнер не найден")
    return partner

@router.put("/partners/me/profile", dependencies=[Depends(partner_required())])
async def update_partner_profile(
    update_data: PartnerUpdateSchema,
    request: Request,
    admins_service: AdminsService = Depends(admins_service)
):
    """Обновление профиля партнера (только для партнера) - ограниченный доступ"""
    # Получаем ID партнера из токена
    partner_id = get_admin_id_from_token(request)
    
    # Фильтруем только разрешенные для изменения поля
    allowed_fields = ["first_name", "last_name", "bio", "ton_wallet_address"]
    filtered_data = {k: v for k, v in update_data.dict(exclude_unset=True).items() if k in allowed_fields}
    
    if not filtered_data:
        raise HTTPException(status_code=400, detail="Нет разрешенных для изменения полей")
    
    partner = await admins_service.update_partner_limited(partner_id, filtered_data)
    if not partner:
        raise HTTPException(status_code=404, detail="Партнер не найден")
    # Партнёру не показываем поле "bio" в ответе
    if isinstance(partner, dict) and "bio" in partner:
        partner.pop("bio", None)
    return partner


@router.patch("/partners/{partner_id}/toggle", dependencies=[Depends(admin_required())])
async def toggle_partner(
    partner_id: int,
    admins_service: AdminsService = Depends(admins_service)
):
    partner = await admins_service.toggle_partner(partner_id)
    if not partner:
        raise HTTPException(status_code=404, detail="Партнер не найден")
    return partner


@router.delete("/partners/{partner_id}", dependencies=[Depends(admin_required())])
async def delete_partner(
    partner_id: int,
    admins_service: AdminsService = Depends(admins_service)
):
    ok = await admins_service.delete_partner(partner_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Партнер не найден")
    return {"message": "Партнер удален", "id": partner_id}


# Реферальная система - поиск партнера по коду (публичный endpoint)
@router.get("/partner/{referral_code}")
async def get_partner_by_referral_code(
    referral_code: str,
    admins_service: AdminsService = Depends(admins_service)
):
    """Получить партнера по реферальному коду (публичный endpoint для бота)"""
    partner = await admins_service.get_partner_by_referral_code(referral_code)
    
    if not partner:
        raise HTTPException(status_code=404, detail="Партнер с таким кодом не найден")
    
    # Возвращаем только необходимые данные для реферальной системы
    return {
        "id": partner.id,
        "partner_code": partner.partner_code,
        "commission_rate": partner.commission_rate,
        "is_active": partner.is_active
    }