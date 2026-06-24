from typing import Optional
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    database_url: Optional[str] = None
    jwt_secret: str = "change-me-for-production-32-char-key-value!"
    jwt_algorithm: str = "HS256"
    jwt_expiration_seconds: int = 3600

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"
