from pydantic_settings import BaseSettings, SettingsConfigDict

# Задача - прочитать и проверить env -> отдать остальному коду


class Settings(BaseSettings):
    # Читаем .env, лишние переменные в нём не считаем ошибкой
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Список настроек, которые проверяем
    database_url: str = "postgresql+psycopg://app:app@localhost:5432/sentiment"
    jwt_secret: str  # Значения по умолчанию нет: без секрета сервис не запустится
    access_token_expire_minutes: int = 60
    model_path: str = "models/sentiment_v1.joblib"


# Один готовый объект на весь проект, которым далее пользуемся
settings = Settings()
