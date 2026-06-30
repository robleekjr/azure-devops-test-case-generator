from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4o-mini"
    replay_watch_path: Optional[str] = None
    database_path: str = "data/sc2_coach.db"
    player_name: Optional[str] = None
    api_host: str = "127.0.0.1"
    api_port: int = 8000

    @property
    def db_path(self) -> Path:
        path = Path(self.database_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def benchmarks_dir(self) -> Path:
        return Path(__file__).parent / "benchmarks"


settings = Settings()
