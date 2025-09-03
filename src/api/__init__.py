from fastapi import APIRouter
from api.users import router as users_router
from api.payments import router as payments_router
from api.admins import router as admins_router
from api.statistics import router as statistics_router
from api.stories import router as stories_router
from api.auth import router as auth_router
from api.withdrawals import router as withdrawals_router


main_router = APIRouter(prefix="/api")

main_router.include_router(auth_router)
main_router.include_router(users_router)
main_router.include_router(payments_router)
main_router.include_router(admins_router)
main_router.include_router(statistics_router)
main_router.include_router(stories_router)
main_router.include_router(withdrawals_router)
