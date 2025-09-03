from models.admins import Admin, AdminRole
from utils.repository import SQLAlchemyRepository

class AdminsRepository(SQLAlchemyRepository):
    model = Admin 