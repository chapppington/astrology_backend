from typing import List

from beanie import Document
from pydantic import BaseModel, Field


class StoryBlock(BaseModel):
    theme_key: str
    theme_title: str
    theme_ru: str
    story_number: int
    content: str


class Story(Document):
    # Custom string identifier stored as Mongo _id
    id: str = Field(alias="_id")

    planet: str
    planet_ru: str
    element: str
    element_ru: str
    element_type: str

    stories: List[StoryBlock] = Field(default_factory=list)

    class Settings:
        name = "stories"
        indexes = ["planet", "element", "element_type"]

    class Config:
        # Allow providing `id` instead of `_id` when creating models
        populate_by_name = True


class PaginatedStoriesResponse(BaseModel):
    items: List[Story]
    total: int
    page: int
    page_size: int
    pages: int