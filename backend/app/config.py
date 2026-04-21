import os
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    LLM_API_KEY: Optional[str] = os.getenv("LLM_API_KEY", "")
    LLM_API_BASE: Optional[str] = os.getenv("LLM_API_BASE", "https://api.openai.com/v1")
    LLM_MODEL: Optional[str] = os.getenv("LLM_MODEL", "gpt-3.5-turbo")
    
    SAVE_DATA_DIR: Optional[str] = os.getenv("SAVE_DATA_DIR", "saves")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
