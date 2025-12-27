"""
Schémas Pydantic pour l'analyse morphologique
"""
from pydantic import BaseModel, Field
from typing import Dict, Literal

class MeasurementsResponse(BaseModel):
    """Mesures corporelles"""
    shoulder_width: float = Field(..., alias="ShoulderWidth", description="Largeur épaules en cm")
    hips: float = Field(..., alias="Hips", description="Largeur hanches en cm")
    waist: float = Field(..., alias="Waist", description="Tour de taille en cm")
    arm_length: float = Field(..., alias="ArmLength", description="Longueur bras en cm")
    leg_length: float = Field(..., alias="LegLength", description="Longueur jambes en cm")
    
    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "ShoulderWidth": 45.32,
                "Hips": 38.21,
                "Waist": 37.59,
                "ArmLength": 68.45,
                "LegLength": 92.18
            }
        }

class MorphologyInfo(BaseModel):
    """Informations sur la morphologie"""
    type: Literal["V", "A", "H", "X", "O"] = Field(..., description="Type de morphologie")
    confidence: Literal["high", "medium", "low"] = Field(..., description="Niveau de confiance qualitatif")
    confidence_numeric: float = Field(..., description="Niveau de confiance numérique (0-1) du modèle ML", ge=0.0, le=1.0)
    ratios: Dict[str, float] = Field(..., description="Ratios anthropométriques")
    probabilities: Dict[str, float] = Field(..., description="Distribution complète des probabilités ML pour chaque morphologie")

class BodyComposition(BaseModel):
    """Composition corporelle (BMI)"""
    bmi: float = Field(..., description="Indice de masse corporelle")
    category: Literal["underweight", "normal", "overweight", "obese"] = Field(..., description="Catégorie BMI")
    bmi_status: str = Field(..., description="Statut BMI en texte")

class Insights(BaseModel):
    """Insights et recommandations"""
    summary: str = Field(..., description="Résumé de l'analyse")
    recommendations: list[str] = Field(..., description="Recommandations basiques")

class AnalysisResponse(BaseModel):
    """Réponse complète d'analyse morphologique"""
    measurements_cm: Dict[str, float] = Field(..., description="Mesures corporelles en cm")
    scale_cm_per_px: float = Field(..., description="Facteur de conversion pixels→cm")
    morphology: MorphologyInfo = Field(..., description="Informations morphologie")
    body_composition: BodyComposition = Field(..., description="Composition corporelle (BMI)")
    insights: Insights = Field(..., description="Insights et recommandations")
    
    class Config:
        json_schema_extra = {
            "example": {
                "measurements_cm": {
                    "shoulder_width": 45.32,
                    "hips": 38.21,
                    "waist": 37.59,
                    "arm_length": 68.45,
                    "leg_length": 92.18
                },
                "scale_cm_per_px": 0.12345,
                "morphology": {
                    "type": "V",
                    "confidence": "high",
                    "confidence_numeric": 0.95,
                    "ratios": {
                        "shoulder_hip_ratio": 1.186,
                        "waist_hip_ratio": 0.984,
                        "leg_height_ratio": 0.526
                    },
                    "probabilities": {
                        "V": 0.95,
                        "A": 0.02,
                        "H": 0.01,
                        "X": 0.01,
                        "O": 0.01
                    }
                },
                "body_composition": {
                    "bmi": 23.5,
                    "category": "normal",
                    "bmi_status": "Normal weight"
                },
                "insights": {
                    "summary": "Your body type is V-shaped with normal BMI.",
                    "recommendations": [
                        "Focus on lower body exercises",
                        "Maintain current diet"
                    ]
                }
            }
        }

