"""
Configuration centralisée avec Pydantic Settings
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List, Optional
from pathlib import Path

class Settings(BaseSettings):
    """Configuration de l'application"""
    
    # API
    API_V1_PREFIX: str = "/api/v1"
    PROJECT_NAME: str = "BodyFit AI API"
    DEBUG: bool = True  # Set to True for development (allows CORS from any origin)
    
    # CORS (format dans .env: CORS_ORIGINS=["http://localhost:3000","http://localhost:8080"])
    # Ou laisser vide pour utiliser les valeurs par défaut
    # For development: allow all origins with ["*"] (not recommended for production)
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:8080",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8080",
        "null"  # Allow file:// protocol for quick testing (development only)
    ]
    
    # Upload
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_MB: int = 10
    ALLOWED_IMAGE_TYPES: List[str] = ["image/jpeg", "image/png", "image/jpg"]
    
    # Paths (relatifs à backend/)
    BODYFIT_AI_PATH: str = "../bodyfit_ai"
    EXERCISES_JSON_PATH: str = "../data-pipeline/data/enriched/exercises.json"
    
    # MediaPipe
    MEDIAPIPE_MIN_DETECTION_CONFIDENCE: float = 0.5
    MEDIAPIPE_MIN_TRACKING_CONFIDENCE: float = 0.5
    MEDIAPIPE_MODEL_COMPLEXITY: int = 2
    
    # Firebase (pour compatibilité future avec Flutter)
    FIREBASE_PROJECT_ID: Optional[str] = None
    FIREBASE_CREDENTIALS_PATH: Optional[str] = None
    USE_FIREBASE_AUTH: bool = False  # Si True, utilise Firebase Auth au lieu de JWT
    
    # Storage Backend
    STORAGE_BACKEND: str = "memory"  # "memory" or "firebase"
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        env_ignore_empty=True,  # Ignore les variables vides
        extra="ignore",  # Ignore les variables supplémentaires dans .env
        env_nested_delimiter="__"  # Pour les variables imbriquées
    )

settings = Settings()

# Créer répertoires nécessaires
Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)

