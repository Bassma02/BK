"""
Exceptions personnalisées pour l'API
"""
from fastapi import Request, status
from fastapi.responses import JSONResponse
import logging

logger = logging.getLogger(__name__)

class CustomException(Exception):
    """Exception de base pour l'application"""
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)

class AnalysisError(CustomException):
    """Erreur lors de l'analyse morphologique"""
    def __init__(self, message: str):
        super().__init__(message, status_code=400)

class FileValidationError(CustomException):
    """Erreur de validation de fichier"""
    def __init__(self, message: str):
        super().__init__(message, status_code=400)

class NotFoundError(CustomException):
    """Ressource non trouvée"""
    def __init__(self, message: str = "Resource not found"):
        super().__init__(message, status_code=404)

class UnauthorizedError(CustomException):
    """Erreur d'authentification"""
    def __init__(self, message: str = "Unauthorized"):
        super().__init__(message, status_code=401)

async def custom_exception_handler(request: Request, exc: CustomException):
    """Handler pour les exceptions personnalisées"""
    logger.error(f"Custom exception: {exc.message}", exc_info=False)
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message}
    )

