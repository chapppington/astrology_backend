from fastapi import APIRouter, HTTPException, Depends
from typing import Optional

from api.dependencies import admin_required, withdrawals_service, admin_or_partner_required
from schemas.withdrawals import (
    WithdrawalRequestSchema,
    WithdrawalResponseSchema,
    WithdrawalListResponseSchema,
    WithdrawalUpdateSchema,
)
from services.withdrawals import WithdrawalsService

router = APIRouter(prefix="/withdrawals", tags=["withdrawals"])


@router.post("", response_model=WithdrawalResponseSchema, dependencies=[Depends(admin_required())])
async def create_withdrawal(
    payload: WithdrawalRequestSchema,
    withdrawals_service: WithdrawalsService = Depends(withdrawals_service)
):
    """Администратор создает заявку на вывод для указанного партнера. Списание печатается в логе."""
    try:    
        result = await withdrawals_service.create_withdrawal(payload.partner_id, payload)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("", response_model=WithdrawalListResponseSchema, dependencies=[Depends(admin_or_partner_required())])
async def list_withdrawals(
    withdrawals_service: WithdrawalsService = Depends(withdrawals_service),
    page: int = 1, 
    page_size: int = 10,
    status: Optional[str] = None,
):
    """Список заявок на вывод (для партнера — только свои, для админа — все). Поддерживает фильтр по статусу."""
    try:
        data = await withdrawals_service.get_withdrawals_with_pagination(None, page, page_size, status)
        return WithdrawalListResponseSchema(**data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/{withdrawal_id}/cancel", response_model=WithdrawalResponseSchema, dependencies=[Depends(admin_required())])
async def cancel_withdrawal(
    withdrawal_id: int,
    withdrawals_service: WithdrawalsService = Depends(withdrawals_service),
):
    try:
        result = await withdrawals_service.cancel_withdrawal(withdrawal_id)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/{withdrawal_id}", response_model=WithdrawalResponseSchema, dependencies=[Depends(admin_required())])
async def update_withdrawal(
    withdrawal_id: int,
    payload: WithdrawalUpdateSchema,
    withdrawals_service: WithdrawalsService = Depends(withdrawals_service),
):
    """Обновить статус/txid/описание заявки на вывод. Только для админов."""
    try:
        result = await withdrawals_service.update_withdrawal(withdrawal_id, payload)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
