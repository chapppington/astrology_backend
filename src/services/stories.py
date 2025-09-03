from typing import Optional
import re
from utils.repository import AbstractRepository
from repositories.stories import StoriesRepository
import json


class StoriesService:
    def __init__(self, repo: AbstractRepository = StoriesRepository):
        # Keep same pattern as UsersService: accept repo class and instantiate
        self.repo: AbstractRepository = repo()

    async def list_stories(self, page: int = 1, page_size: int = 10, search: Optional[str] = None):
        """Список историй с опциональным полнотекстовым поиском по нескольким полям.

        Поиск выполняется по полям: _id, planet, planet_ru, element, element_ru, element_type,
        а также по вложенным историям: stories.theme_key, stories.theme_title, stories.theme_ru, stories.content.
        """
        if search and search.strip():
            # Экранируем спецсимволы regex, чтобы не падать на вводе типа "\\" и т.п.
            safe = re.escape(search.strip())
            # Используем $regex с опцией i для регистронезависимого поиска по нескольким полям
            query = {
                "$or": [
                    {"_id": {"$regex": safe, "$options": "i"}},
                    {"planet": {"$regex": safe, "$options": "i"}},
                    {"planet_ru": {"$regex": safe, "$options": "i"}},
                    {"element": {"$regex": safe, "$options": "i"}},
                    {"element_ru": {"$regex": safe, "$options": "i"}},
                    {"element_type": {"$regex": safe, "$options": "i"}},
                    {"stories.theme_key": {"$regex": safe, "$options": "i"}},
                    {"stories.theme_title": {"$regex": safe, "$options": "i"}},
                    {"stories.theme_ru": {"$regex": safe, "$options": "i"}},
                ]
            }
            return await self.repo.find_with_pagination(page=page, page_size=page_size, filters=query)

        return await self.repo.find_with_pagination(page=page, page_size=page_size)

    async def get_story_by_id(self, story_id: str):
        """Получить историю по ID"""
        return await self.repo.find_by_id(story_id)

    async def get_all_stories(self):
        """Получить все истории без пагинации"""
        return await self.repo.find_all()

    async def update_story(self, story_id: str, update_data: dict):
        """Обновить историю по ID"""
        return await self.repo.update_one(story_id, update_data)

    async def get_db_dump(self) -> str:
        """Получить дамп БД в формате JSON строки"""
        try:
            stories = await self.get_all_stories()
            
            # Конвертируем Beanie документы в словари с правильным форматом _id
            stories_dict = []
            for story in stories:
                story_dict = story.model_dump()
                
                # Создаем новый словарь с _id первым полем
                new_story_dict = {}
                
                # Сначала добавляем _id
                if "id" in story_dict:
                    new_story_dict["_id"] = story_dict["id"]
                elif "_id" in story_dict:
                    new_story_dict["_id"] = str(story_dict["_id"])
                else:
                    continue
                
                # Затем добавляем все остальные поля
                for key, value in story_dict.items():
                    if key != "id":  # Пропускаем старое поле id
                        new_story_dict[key] = value
                
                stories_dict.append(new_story_dict)
            
            json_content = json.dumps(stories_dict, ensure_ascii=False, indent=2, default=str)
            
            return json_content
            
        except Exception as e:
            raise

    async def bulk_update_from_uploaded_file(self, file_content: str) -> dict:
        """
        Массовое обновление базы данных из загруженного JSON файла.
        Стирает всю коллекцию stories и перезаписывает из файла.
        
        Args:
            file_content: Содержимое загруженного JSON файла
            
        Returns:
            dict: Результат операции с количеством обновленных записей
        """
        try:
            # Парсим JSON из содержимого файла
            stories_data = json.loads(file_content)
            
            # Проверяем, что это список
            if not isinstance(stories_data, list):
                raise ValueError("JSON файл должен содержать список историй")
            
            # Очищаем всю коллекцию (удаляем все документы)
            delete_result = await self.repo.delete_many()
            
            # Добавляем новые записи
            added_count = 0
            for i, story_data in enumerate(stories_data):
                # Убеждаемся, что у каждой записи есть _id
                if "_id" not in story_data:
                    continue
                
                # Добавляем запись
                try:
                    result = await self.repo.add_one(story_data)
                    added_count += 1
                except Exception as e:
                    raise
            
            return {
                "success": True,
                "message": f"База данных успешно обновлена",
                "deleted_count": "all",  # Удалили все
                "added_count": added_count
            }
            
        except json.JSONDecodeError as e:
            return {
                "success": False,
                "message": f"Ошибка парсинга JSON файла: {str(e)}",
                "error": "JSONDecodeError"
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"Произошла ошибка при обновлении базы: {str(e)}",
                "error": str(type(e).__name__)
            }


