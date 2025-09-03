from fastapi import APIRouter, Query, Depends, Response, HTTPException, UploadFile, File
from fastapi.responses import JSONResponse

from schemas.stories import PaginatedStoriesResponse
from services.stories import StoriesService
from api.dependencies import bot_auth_required, stories_service, admin_or_partner_required

router = APIRouter(prefix="/stories", tags=["stories"])


@router.get("/", response_model=PaginatedStoriesResponse, dependencies=[Depends(admin_or_partner_required())])
async def get_stories(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    search: str = Query(None, description="Поиск по любым полям"),
    storiesService: StoriesService = Depends(stories_service),
):
    return await storiesService.list_stories(page=page, page_size=page_size, search=search)


@router.get("/dump", dependencies=[Depends(admin_or_partner_required())])
async def get_stories_dump(
    storiesService: StoriesService = Depends(stories_service),
):
    """Получить полный дамп коллекции stories в формате JSON"""
    json_content = await storiesService.get_db_dump()
    
    return Response(
        content=json_content,
        media_type="application/json",
        headers={
            "Content-Disposition": "attachment; filename=db_dump.json"
        }
    )


@router.get("/{story_id}", dependencies=[Depends(bot_auth_required)])
async def get_story_by_id(
    story_id: str,
    storiesService: StoriesService = Depends(stories_service),
):
    """Получить историю по ID"""
    story = await storiesService.get_story_by_id(story_id)
    
    if not story:
        raise HTTPException(status_code=404, detail="История не найдена")
    
    return story


@router.post("/bulk-update", dependencies=[Depends(admin_or_partner_required())])
async def bulk_update_stories(
    file: UploadFile = File(..., description="JSON файл с историями"),
    storiesService: StoriesService = Depends(stories_service),
):
    """
    Массовое обновление базы данных из загруженного JSON файла.
    Стирает всю коллекцию stories и перезаписывает из файла.
    """
    # Проверяем тип файла
    if not file.filename.endswith('.json'):
        raise HTTPException(
            status_code=400, 
            detail="Файл должен быть в формате JSON"
        )
    
    try:
        # Читаем содержимое файла
        file_content = await file.read()
        content_str = file_content.decode('utf-8')
        
        # Вызываем сервис для обновления
        result = await storiesService.bulk_update_from_uploaded_file(content_str)
        
        if not result["success"]:
            raise HTTPException(
                status_code=500, 
                detail=f"Ошибка обновления: {result['message']}"
            )
        
        return JSONResponse(
            content=result,
            status_code=200
        )
        
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400, 
            detail="Файл должен быть в кодировке UTF-8"
        )
    except HTTPException:
        # Перебрасываем HTTPException как есть
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Ошибка обработки файла: {str(e)}"
        )


@router.put("/{story_id}", dependencies=[Depends(admin_or_partner_required())])
async def update_story(
    story_id: str,
    update_data: dict,
    storiesService: StoriesService = Depends(stories_service),
):
    """Обновить историю по ID"""
    result = await storiesService.update_story(story_id, update_data)
    
    if not result:
        raise HTTPException(status_code=404, detail="История не найдена")
    
    return {"message": "История успешно обновлена", "story_id": story_id}


