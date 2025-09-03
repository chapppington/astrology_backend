from fastapi import APIRouter, Depends
from schemas.statistics import DashboardStatisticsSchema, PartnerStatisticsSchema
from services.statistics import StatisticsService
from api.dependencies import statistics_service, admin_or_partner_required, get_current_admin_id

router = APIRouter(prefix="/statistics", tags=["statistics"])

@router.get("/dashboard", response_model=DashboardStatisticsSchema, dependencies=[Depends(admin_or_partner_required())])
async def get_dashboard(statistics_service: StatisticsService = Depends(statistics_service)):
    return await statistics_service.get_dashboard()


@router.get("/partner", response_model=PartnerStatisticsSchema, dependencies=[Depends(admin_or_partner_required())])
async def get_partner_stats(
    admin_id: int = Depends(get_current_admin_id),
    statistics_service: StatisticsService = Depends(statistics_service),
):
    return await statistics_service.get_partner_stats(admin_id)
