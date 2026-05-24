from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    POSTGRES_USER: str = "user"
    POSTGRES_PASSWORD: str = "password"
    POSTGRES_DB: str = "gcc_career_os"
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/gcc_career_os"
    
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    
    GEMINI_API_KEY: str = ""
    OLLAMA_HOST: str = "http://localhost:11434"
    OPENCLAW_API_KEY: str = ""

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()

import os
from dotenv import set_key

def update_env_file(updates: dict):
    global settings
    env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), ".env")
    if not os.path.exists(env_path):
        with open(env_path, "w", encoding="utf-8") as f:
            f.write("")
            
    for k, v in updates.items():
        if v is not None:
            set_key(env_path, k, str(v))
            os.environ[k] = str(v)
            
    # Reload settings
    settings = Settings()
