from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    # Pyrogram userbot credentials
    api_id: int
    api_hash: str
    session_name: str = "bm_userbot"
    
    # Bot names
    event_bot_name: str = "EventBot"
    request_bot_name: str = "RequestBot"
    
    # Business Manager
    business_manager_id: int = 999888777  # Telegram ID бизнес-менеджера
    
    # Storage
    storage_path: Path = Path("./data")
    
    # OpenAI
    openai_api_key: str = ""
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
