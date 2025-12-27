"""
Endpoints for morphology ML model health and info.
"""
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Dict
from app.ml.morphology_loader import get_model_info

router = APIRouter()


class MorphologyHealthResponse(BaseModel):
    """Response for morphology model health check"""
    model_loaded: bool
    model_classes: List[str]
    features_expected_count: int
    feature_names: List[str]
    artifact_paths: Dict[str, str]
    artifacts_exist: Dict[str, bool]


@router.get("/morphology/health", response_model=MorphologyHealthResponse)
async def morphology_health():
    """
    Health check endpoint for morphology ML model.
    
    Returns information about:
    - Whether the model is loaded
    - Model classes (A, V, H, X, O)
    - Expected feature count and names
    - Artifact file paths and existence
    
    No image required - just checks model availability.
    """
    info = get_model_info()
    
    return MorphologyHealthResponse(
        model_loaded=info["model_loaded"],
        model_classes=info["model_classes"],
        features_expected_count=info["features_expected_count"],
        feature_names=info["feature_names"],
        artifact_paths=info["artifact_paths"],
        artifacts_exist=info["artifacts_exist"]
    )

