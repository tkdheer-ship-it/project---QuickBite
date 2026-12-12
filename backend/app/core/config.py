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
        development_origins = [
            "http://127.0.0.1:5500",
            "http://localhost:5500",
            "http://127.0.0.1:5501",
            "http://localhost:5501",
        ]
        configured_origins = os.getenv("CORS_ORIGINS", "")
        production_origins = [
            origin.strip()
            for origin in configured_origins.split(",")
            if origin.strip()
        ]
        return list(dict.fromkeys([*development_origins, *production_origins]))

    @property
    def gemini_api_key(self) -> str | None:
        return os.getenv("GEMINI_API_KEY")

    @property
    def ai_requests_per_hour(self) -> int:
        return int(os.getenv("AI_REQUESTS_PER_HOUR", "10"))


settings = Settings()

