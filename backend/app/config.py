from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    # App settings
    APP_NAME: str = "VisualScript"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"
    
    # Server settings
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    
    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ]
    
    # Database
    DATABASE_URL: str = "sqlite:///./projects/visualscript.db"
    
    # External APIs
    MESHY_API_KEY: str = ""
    MESHY_API_URL: str = "https://api.meshy.ai/openapi/v2"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama2"
    
    # Blender MCP
    BLENDER_MCP_HOST: str = "localhost"
    BLENDER_MCP_PORT: int = 5000
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
