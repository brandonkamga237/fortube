"""Application configuration settings."""

import os
from functools import lru_cache
from pathlib import Path
from dotenv import load_dotenv

# Load api/.env regardless of the working directory
load_dotenv(Path(__file__).resolve().parents[3] / ".env")


class Settings:
    """Application settings."""

    def __init__(self):
        self.download_folder: str = os.getenv("DOWNLOAD_FOLDER", "storage/downloads")
        self.host: str = os.getenv("HOST", "0.0.0.0")
        self.port: int = int(os.getenv("PORT", "8000"))
        self.debug: bool = os.getenv("DEBUG", "false").lower() == "true"
        self.admin_secret: str = os.getenv("ADMIN_SECRET", "FT2024AB")
        self.db_path: str = os.getenv("DB_PATH", "storage/analytics.db")

        # Ensure storage folder exists
        Path(self.download_folder).mkdir(parents=True, exist_ok=True)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
