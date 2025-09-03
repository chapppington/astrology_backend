from fastapi import HTTPException, Request, FastAPI
from fastapi.responses import JSONResponse
from authx.exceptions import MissingTokenError


async def http_exception_handler(request: Request, exc: HTTPException):
    """Обработчик HTTP исключений для красивого отображения ошибок"""
    if exc.status_code == 403:
        return JSONResponse(
            status_code=403,
            content={
                "error": "Доступ запрещен",
                "message": "У вас нет доступа к этому ресурсу. Необходима авторизация.",
                "status_code": 403,
            }
        )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code
        }
    )


async def missing_token_exception_handler(request: Request, exc: MissingTokenError):
    """Обработчик исключения MissingTokenError для возврата 403 статуса"""
    return JSONResponse(
        status_code=403,
        content={
            "error": "Доступ запрещен",
            "message": "У вас нет доступа к этому ресурсу. Необходима авторизация.",
            "status_code": 403,
            "detail": "Требуется авторизация администратора"
        }
    )


def register_exception_handlers(app: FastAPI):
    """Регистрирует все обработчики исключений в приложении"""
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(MissingTokenError, missing_token_exception_handler)
    # Здесь можно добавить другие обработчики исключений
    # app.add_exception_handler(ValidationError, validation_exception_handler)
    # app.add_exception_handler(RequestValidationError, request_validation_exception_handler) 