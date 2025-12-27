"""
Schémas Pydantic pour les données utilisateur
"""
from pydantic import BaseModel, Field
from typing import Optional, Literal

class UserProfile(BaseModel):
    """Profil utilisateur pour l'analyse"""
    height_cm: float = Field(..., gt=0, le=300, description="Taille en cm")
    weight_kg: float = Field(..., gt=0, le=500, description="Poids en kg")
    age: Optional[int] = Field(None, gt=0, le=150, description="Âge en années")
    gender: Optional[Literal["male", "female"]] = Field(None, description="Genre")
    goal: Optional[Literal["weight_loss", "muscle_gain", "maintenance", "endurance"]] = Field(
        None, 
        description="Objectif fitness"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "height_cm": 175.0,
                "weight_kg": 70.0,
                "age": 30,
                "gender": "male",
                "goal": "weight_loss"
            }
        }

