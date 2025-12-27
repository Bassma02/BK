"""
Endpoint de santé pour monitoring
"""
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()

class HealthResponse(BaseModel):
    """Réponse health check"""
    status: str
    version: str

@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Endpoint de santé pour vérifier que l'API fonctionne.
    Utilisé pour monitoring et health checks.
    """
    return HealthResponse(status="healthy", version="1.0.0")

