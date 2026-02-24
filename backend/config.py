from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', case_sensitive=False)

    APP_NAME: str = 'loan-engine'
    ENVIRONMENT: str = 'development'
    DEBUG: bool = True

    DATABASE_URL: str = 'postgresql+asyncpg://postgres:postgres@localhost:5432/loan_engine'
    DATABASE_URL_SYNC: str = 'postgresql://postgres:postgres@localhost:5432/loan_engine'

    SECRET_KEY: str = 'change-this-secret'
    JWT_ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    STORAGE_TYPE: str = 'local'
    LOCAL_STORAGE_PATH: str = './storage'
    S3_BUCKET_NAME: str = ''
    S3_REGION: str = 'us-east-1'
    AWS_ACCESS_KEY_ID: str = ''
    AWS_SECRET_ACCESS_KEY: str = ''

    CORS_ORIGINS: list[str] = Field(default_factory=lambda: ['http://localhost:5173', 'http://localhost:3000'])


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
