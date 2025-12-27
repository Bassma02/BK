"""
Schémas Pydantic pour les programmes d'entraînement.
"""
from typing import List, Optional, Literal
from pydantic import BaseModel, Field
from app.schemas.strategy import StrategyResult


class ExercisePrescription(BaseModel):
    """Prescription d'un exercice dans une session"""
    exercise_id: str = Field(..., description="ID de l'exercice")
    exercise_name: str = Field(..., description="Nom de l'exercice")
    target: str = Field(..., description="Groupe musculaire ciblé")
    body_part: str = Field(..., description="Partie du corps")
    equipment: str = Field(..., description="Équipement nécessaire")
    mediaUrl: Optional[str] = Field(None, description="URL to exercise GIF/image (for Flutter display)")
    sets: Optional[int] = Field(None, description="Nombre de séries")
    reps: Optional[int] = Field(None, description="Nombre de répétitions")
    duration_seconds: Optional[int] = Field(None, description="Durée en secondes (pour cardio)")
    rest_seconds: int = Field(30, description="Temps de repos en secondes")
    reason: str = Field(..., description="Raison de l'inclusion dans le programme")


class SessionPlan(BaseModel):
    """Plan d'une session d'entraînement"""
    day: int = Field(..., ge=1, le=7, description="Jour de la semaine (1=Lundi, 7=Dimanche)")
    session_type: Literal["full_body", "upper_body", "lower_body", "core", "cardio", "mixed"] = Field(..., description="Type de session")
    warm_up: List[ExercisePrescription] = Field(default_factory=list, description="Échauffement")
    main_workout: List[ExercisePrescription] = Field(..., description="Exercices principaux")
    cool_down: List[ExercisePrescription] = Field(default_factory=list, description="Retour au calme")
    estimated_duration_min: int = Field(..., description="Durée estimée en minutes")


class WeeklyProgram(BaseModel):
    """Programme hebdomadaire complet"""
    sessions_per_week: int = Field(..., ge=2, le=6, description="Nombre de sessions")
    minutes_per_session: int = Field(..., ge=20, le=90, description="Durée par session")
    week_plan: List[SessionPlan] = Field(..., description="Plan de la semaine")
    total_exercises: int = Field(..., description="Nombre total d'exercices uniques")


class ProgramResult(BaseModel):
    """Résultat complet du programme généré"""
    strategy: StrategyResult = Field(..., description="Stratégie utilisée")
    program: WeeklyProgram = Field(..., description="Programme hebdomadaire")
    metadata: dict = Field(default_factory=dict, description="Métadonnées (exercices filtrés, etc.)")


from app.schemas.strategy import UserProfileForStrategy, MorphologyInput, BMIInfo

class ProgramRequest(BaseModel):
    """Requête pour générer un programme"""
    profile: UserProfileForStrategy = Field(..., description="Profil utilisateur")
    morphology: MorphologyInput = Field(..., description="Résultat morphologie ML")
    bmi_info: BMIInfo = Field(..., description="Informations BMI")

