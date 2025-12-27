"""
Schémas Pydantic pour les recommandations d'exercices.
"""
from typing import List, Optional
from pydantic import BaseModel, Field
from app.schemas.exercise import Exercise


class RecommendedExercise(BaseModel):
    """Exercice recommandé avec score"""
    exercise: Exercise = Field(..., description="Exercice recommandé")
    score: float = Field(..., ge=0.0, description="Score de pertinence (0-200+)")
    reason: str = Field(..., description="Raison de la recommandation")


class RecommendationSummary(BaseModel):
    """Résumé des recommandations"""
    summary: str = Field(..., description="Résumé textuel des recommandations")
    focus_areas: List[str] = Field(..., description="Zones corporelles à cibler")


class RecommendationResponse(BaseModel):
    """Réponse pour les recommandations d'exercices"""
    morphology: str = Field(..., description="Type de morphologie (V/A/H/X/O)")
    goal: Optional[str] = Field(None, description="Objectif utilisateur")
    user_level: Optional[str] = Field(None, description="Niveau utilisateur")
    recommendations: List[RecommendedExercise] = Field(..., description="Liste des exercices recommandés")
    summary: RecommendationSummary = Field(..., description="Résumé des recommandations")
    total_exercises_evaluated: int = Field(..., description="Nombre total d'exercices évalués")


class GenerateRecommendationRequest(BaseModel):
    """Requête pour générer des recommandations"""
    morphology: str = Field(..., description="Type de morphologie (V/A/H/X/O)")
    goal: Optional[str] = Field(None, description="Objectif (weight_loss, muscle_gain, maintenance, endurance)")
    user_level: Optional[str] = Field(None, description="Niveau (beginner, intermediate, advanced)")
    equipment_available: Optional[List[str]] = Field(None, description="Équipements disponibles")
    limit: int = Field(10, ge=1, le=50, description="Nombre d'exercices à retourner")
    min_score: float = Field(20.0, ge=0.0, description="Score minimum pour inclure un exercice")

