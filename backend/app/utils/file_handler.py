"""
Gestion des fichiers uploadés (images)
"""
import uuid
from pathlib import Path
from typing import Optional
import aiofiles
from app.core.config import settings
from app.core.exceptions import FileValidationError
import logging

logger = logging.getLogger(__name__)

async def save_uploaded_image(image_data: bytes, filename: Optional[str] = None) -> Path:
    """
    Sauvegarde une image uploadée dans le répertoire uploads.
    
    Args:
        image_data: Bytes de l'image
        filename: Nom de fichier original (optionnel)
    
    Returns:
        Path: Chemin vers le fichier sauvegardé
    
    Raises:
        FileValidationError: Si la validation échoue
    """
    # Validation taille
    size_mb = len(image_data) / (1024 * 1024)
    if size_mb > settings.MAX_UPLOAD_SIZE_MB:
        raise FileValidationError(
            f"Fichier trop volumineux. Taille max: {settings.MAX_UPLOAD_SIZE_MB}MB"
        )
    
    # Validation type MIME basique (vérifier les premiers bytes)
    if not _is_valid_image(image_data):
        raise FileValidationError(
            f"Type de fichier non supporté. Types autorisés: {settings.ALLOWED_IMAGE_TYPES}"
        )
    
    # Générer nom de fichier unique
    if filename:
        ext = Path(filename).suffix or ".jpg"
    else:
        ext = ".jpg"
    
    unique_filename = f"{uuid.uuid4()}{ext}"
    file_path = Path(settings.UPLOAD_DIR) / unique_filename
    
    # Sauvegarder fichier
    try:
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(image_data)
        logger.info(f"Image sauvegardée: {file_path}")
        return file_path
    except Exception as e:
        logger.error(f"Erreur sauvegarde image: {str(e)}")
        raise FileValidationError(f"Erreur lors de la sauvegarde: {str(e)}")

def _is_valid_image(image_data: bytes) -> bool:
    """
    Vérifie si les bytes correspondent à une image valide (JPEG/PNG).
    
    Args:
        image_data: Bytes de l'image
    
    Returns:
        bool: True si image valide
    """
    if len(image_data) < 4:
        return False
    
    # JPEG: FF D8 FF
    if image_data[:3] == b'\xff\xd8\xff':
        return True
    
    # PNG: 89 50 4E 47
    if image_data[:4] == b'\x89PNG':
        return True
    
    return False

def delete_file(file_path: Path) -> bool:
    """
    Supprime un fichier.
    
    Args:
        file_path: Chemin vers le fichier
    
    Returns:
        bool: True si supprimé avec succès
    """
    try:
        if file_path.exists():
            file_path.unlink()
            logger.info(f"Fichier supprimé: {file_path}")
            return True
        return False
    except Exception as e:
        logger.warning(f"Erreur suppression fichier {file_path}: {str(e)}")
        return False

