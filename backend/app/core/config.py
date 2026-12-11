import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


class Settings:
    @property
    def database_url(self) -> str | None:
        return os.getenv("DATABASE_URL")

    @property
    def jwt_secret_key(self) -> str | None:
        return os.getenv("JWT_SECRET_KEY")

    @property
    def jwt_algorithm(self) -> str:
        return os.getenv("JWT_ALGORITHM", "HS256")

    @property
    def access_token_expire_minutes(self) -> int:
        return int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

    @property
    def cors_origins(self) -> list[str]:
        value = os.getenv(
            "CORS_ORIGINS",
            "http://localhost:8000,http://127.0.0.1:8000,http://localhost:5500,http://127.0.0.1:5500,http://localhost:5501,http://127.0.0.1:5501,http://localhost:5173,http://127.0.0.1:5173",
        )
        return [origin.strip() for origin in value.split(",") if origin.strip()]

    @property
    def gemini_api_key(self) -> str | None:
        return os.getenv("GEMINI_API_KEY")

    @property
    def ai_requests_per_hour(self) -> int:
        return int(os.getenv("AI_REQUESTS_PER_HOUR", "10"))


settings = Settings()

