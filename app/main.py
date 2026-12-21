from fastapi import FastAPI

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
