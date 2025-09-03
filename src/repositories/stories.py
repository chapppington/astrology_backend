from schemas.stories import Story
from utils.repository import MongoDBRepository


class StoriesRepository(MongoDBRepository):
    model = Story
