"""
Schémas Pydantic pour la stratégie d'entraînement.
"""
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class AvailabilityProfile(BaseModel):
    """Profil de disponibilité utilisateur"""
    sessions_per_week: int = Field(..., ge=2, le=6, description="Nombre de sessions par semaine")
    minutes_per_session: int = Field(..., ge=20, le=90, description="Durée par session en minutes")


class UserProfileForStrategy(BaseModel):
    """Profil utilisateur pour la stratégie d'entraînement"""
    sex: Literal["male", "female"] = Field(..., description="Sexe")
    age: int = Field(..., ge=13, le=100, description="Âge en années")
    height_cm: float = Field(..., gt=0, description="Taille en cm")
    weight_kg: float = Field(..., gt=0, description="Poids en kg")
    fitness_level: Literal["beginner", "intermediate", "advanced"] = Field(..., description="Niveau de fitness")
    main_goal: Literal["fat_loss", "muscle_gain", "health", "return_to_sport"] = Field(..., description="Objectif principal")
    injuries: List[str] = Field(default_factory=list, description="Liste des blessures (knees, back, shoulders, etc.)")
    availability: AvailabilityProfile = Field(..., description="Disponibilité")
    equipment_available: Literal["none", "bodyweight", "dumbbells", "gym"] = Field(..., description="Équipement disponible")


class MorphologyInput(BaseModel):
    """Résultat de morphologie ML (input pour stratégie)"""
    type: Literal["V", "A", "H", "X", "O"] = Field(..., description="Type de morphologie")
    confidence: Literal["high", "medium", "low"] = Field(..., description="Confiance qualitative")
    confidence_numeric: float = Field(..., ge=0.0, le=1.0, description="Confiance numérique")


class BMIInfo(BaseModel):
    """Informations BMI"""
    bmi: float = Field(..., description="Valeur BMI")
    category: Literal["underweight", "normal", "overweight", "obese"] = Field(..., description="Catégorie BMI")


class FocusDistribution(BaseModel):
    """Distribution des focus d'entraînement (doit sommer à 100%)"""
    cardio_pct: float = Field(..., ge=0, le=100, description="Pourcentage cardio")
    upper_body_pct: float = Field(..., ge=0, le=100, description="Pourcentage haut du corps")
    lower_body_pct: float = Field(..., ge=0, le=100, description="Pourcentage bas du corps")
    core_pct: float = Field(..., ge=0, le=100, description="Pourcentage core")
    
    def total(self) -> float:
        """Vérifie que la somme est proche de 100%"""
        return self.cardio_pct + self.upper_body_pct + self.lower_body_pct + self.core_pct


class StrategyResult(BaseModel):
    """Résultat de la stratégie d'entraînement"""
    strategy_type: Literal["fat_loss", "balanced", "strength", "recovery"] = Field(..., description="Type de stratégie")
    intensity_level: Literal["low", "moderate", "high"] = Field(..., description="Niveau d'intensité")
    impact_level: Literal["low", "medium", "high"] = Field(..., description="Niveau d'impact")
    recommended_frequency: int = Field(..., ge=2, le=6, description="Fréquence recommandée (sessions/semaine)")
    recommended_session_duration_min: int = Field(..., ge=20, le=90, description="Durée recommandée par session (minutes)")
    focus_distribution: FocusDistribution = Field(..., description="Distribution des focus")
    rationale: List[str] = Field(..., description="Raisons expliquant la stratégie")


class StrategyRequest(BaseModel):
    """Requête pour générer une stratégie"""
    profile: UserProfileForStrategy = Field(..., description="Profil utilisateur")
    morphology: MorphologyInput = Field(..., description="Résultat morphologie ML")
    bmi_info: BMIInfo = Field(..., description="Informations BMI")

