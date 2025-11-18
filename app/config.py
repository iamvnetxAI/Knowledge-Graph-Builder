import os
from typing import List
from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()

class Settings(BaseSettings):
    # AI Configuration
    ollama_host: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    ai_model: str = os.getenv("AI_MODEL", "llama3.1:8b")
    ai_temperature: float = float(os.getenv("AI_TEMPERATURE", "0.1"))
    ai_timeout: int = int(os.getenv("AI_TIMEOUT", "120"))
    
    # Database
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./knowledge_graph.db")
    
    # File Storage
    upload_dir: str = os.getenv("UPLOAD_DIR", "./uploads")
    max_file_size: int = int(os.getenv("MAX_FILE_SIZE", "10485760"))  # 10MB
    
    # Security
    secret_key: str = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
    algorithm: str = os.getenv("ALGORITHM", "HS256")
    access_token_expire_minutes: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    
    # Server
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "8000"))
    debug: bool = os.getenv("DEBUG", "True").lower() == "true"
    
    # Ollama Model Recommendations
    recommended_models: List[str] = [
        "llama3.1:8b",      # Best balance of speed and accuracy
        "mistral:7b",       # Good for relationship extraction
        "llama3.1:70b",     # Highest accuracy (requires more resources)
        "phi3:14b"          # Lightweight alternative
    ]

settings = Settings()

# Ensure upload directory exists
os.makedirs(settings.upload_dir, exist_ok=True)