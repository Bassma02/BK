"""
Schémas Pydantic pour la validation de photos
"""
from pydantic import BaseModel, Field
from typing import List, Literal, Optional, Dict, Any

class PhotoValidationResponse(BaseModel):
    """Réponse de validation de photo"""
    status: Literal["ok", "invalid_photo"] = Field(..., description="Statut de validation")
    reasons: List[str] = Field(default_factory=list, description="Raisons de rejet si invalid")
    tips: List[str] = Field(default_factory=list, description="Conseils pour retirer la photo")
    debug: Optional[Dict[str, Any]] = Field(None, description="Informations de debug (optionnel)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "ok",
                "reasons": [],
                "tips": [],
                "debug": {
                    "landmarks_count": 33,
                    "visibility_avg": 0.85,
                    "detected_keypoints": ["nose", "shoulders", "hips", "ankles"]
                }
            }
        }

