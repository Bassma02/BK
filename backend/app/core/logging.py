"""
Configuration du logging structuré
"""
import logging
import sys
from pathlib import Path

def setup_logging():
    """Configure le logging structuré pour l'application"""
    # Créer répertoire logs si nécessaire
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # Configuration logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(log_dir / "backend.log", encoding="utf-8")
        ]
    )
    
    # Réduire verbosité bibliothèques externes
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("mediapipe").setLevel(logging.WARNING)
    
    logger = logging.getLogger(__name__)
    logger.info("Logging configuré")

