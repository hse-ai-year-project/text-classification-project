from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

# Выполняется config.py
from app.core.config import settings  # noqa: F401  (проверяем настройки при запуске)
from app.routes import auth, forward, health, history, info  # Импорт модулей

app = FastAPI(title="Financial news sentiment", version="1")

# Подключаем маршруты из каждого файла. Без этого адреса бы не работали
app.include_router(info.router)
app.include_router(health.router)
app.include_router(forward.router)
app.include_router(auth.router)
app.include_router(history.router)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    if not request.url.path.startswith("/auth/"):
        return await request_validation_exception_handler(request, exc)
    # В стандартной ошибке валидации поле input может содержать пароль.
    errors = [{key: error[key] for key in ("loc", "msg", "type")} for error in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": errors})


@app.exception_handler(SQLAlchemyError)
async def database_error(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "База данных недоступна"})
