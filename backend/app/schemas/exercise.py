"""
Schémas Pydantic pour les exercices
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class ExerciseSource(BaseModel):
    """Source de l'exercice"""
    provider: str
    source_id: str
    gifUrl: Optional[str] = None


class JointLoad(BaseModel):
    """Charge sur les articulations"""
    knee: Optional[str] = None
    back: Optional[str] = None
    shoulder: Optional[str] = None


class Contraindications(BaseModel):
    """Contre-indications"""
    knee: bool = False
    back: bool = False
    shoulder: bool = False


class IntensityProfile(BaseModel):
    """Profil d'intensité de l'exercice"""
    rep_ranges: List[int] = Field(default_factory=list)
    rest_seconds: List[int] = Field(default_factory=list)
    rpe: List[int] = Field(default_factory=list)


class Exercise(BaseModel):
    """Modèle d'exercice complet"""
    id: str
    name: str
    source: ExerciseSource
    bodyPart: str
    target: str
    equipment: str
    type: str
    goal_tags: List[str] = Field(default_factory=list)
    movement_pattern: Optional[str] = None
    impact: Optional[str] = None
    joint_load: Optional[JointLoad] = None
    contraindications: Optional[Contraindications] = None
    level_min: Optional[str] = None
    level_max: Optional[str] = None
    intensity_profile: Optional[IntensityProfile] = None
    mediaUrl: str = Field(..., description="URL to exercise GIF/image (never null, with fallback)")


class ExerciseListResponse(BaseModel):
    """Réponse pour la liste d'exercices"""
    total: int
    limit: int
    offset: int
    exercises: List[Exercise]


class ExerciseDetailResponse(BaseModel):
    """Réponse pour un exercice détaillé"""
    exercise: Exercise
