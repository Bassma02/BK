"""
Endpoints pour les recommandations d'exercices personnalisées.
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List
from app.services.recommendation_service import recommend_exercises, get_recommendation_summary
from app.schemas.recommendation import (
    RecommendationResponse,
    RecommendedExercise,
    RecommendationSummary,
    GenerateRecommendationRequest
)
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/recommendations", response_model=RecommendationResponse)
async def get_recommendations(
    morphology: str = Query(..., description="Type de morphologie (V/A/H/X/O)"),
    goal: Optional[str] = Query(None, description="Objectif (weight_loss, muscle_gain, maintenance, endurance)"),
    user_level: Optional[str] = Query(None, description="Niveau (beginner, intermediate, advanced)"),
    equipment: Optional[str] = Query(None, description="Équipement disponible (comma-separated: 'body weight,dumbbell')"),
    limit: int = Query(10, ge=1, le=50, description="Nombre d'exercices à retourner"),
    min_score: float = Query(20.0, ge=0.0, description="Score minimum")
):
    """
    Recommande des exercices personnalisés basés sur la morphologie et les objectifs.
    
    **Workflow complet** :
    1. Utilisateur upload photo → `/api/v1/analysis/analyze`
    2. Reçoit `morphology` (V/A/H/X/O) + `goal` (optionnel)
    3. Appelle cet endpoint avec `morphology` + `goal`
    4. Reçoit exercices recommandés avec scores
    
    **Exemples** :
    - V Shape + weight_loss → Focus lower body + cardio
    - A Shape + muscle_gain → Focus upper body + strength
    - X Shape + maintenance → Full body balance
    
    **Scoring** :
    - Score basé sur morphologie (primary targets: +80, secondary: +40)
    - Bonus objectif (weight_loss: +50 cardio, muscle_gain: +50 strength)
    - Bonus équipement disponible (+15)
    - Bonus niveau utilisateur (+20 si match)
    """
    # Valider morphologie
    if morphology.upper() not in ['V', 'A', 'H', 'X', 'O']:
        raise HTTPException(
            status_code=400,
            detail=f"Morphology invalide: {morphology}. Doit être V, A, H, X, ou O"
        )
    
    morphology = morphology.upper()
    
    # Parser équipements (comma-separated)
    equipment_list = None
    if equipment:
        equipment_list = [eq.strip() for eq in equipment.split(',') if eq.strip()]
    
    try:
        # Obtenir recommandations
        scored_exercises = recommend_exercises(
            morphology=morphology,
            goal=goal,
            user_level=user_level,
            equipment_available=equipment_list,
            limit=limit,
            min_score=min_score
        )
        
        # Générer résumé
        summary_data = get_recommendation_summary(morphology, goal)
        
        # Formater réponse avec raisons
        recommendations = []
        for exercise, score in scored_exercises:
            # Générer raison basée sur le score
            reason_parts = []
            
            # Raison morphologie
            if morphology in ['V', 'A']:
                lower_targets = ['glutes', 'quads', 'hamstrings', 'calves', 'upper legs']
                upper_targets = ['pectorals', 'delts', 'chest', 'shoulders', 'back', 'biceps', 'triceps', 'lats', 'upper back', 'upper arms']
                if exercise.target.lower() in lower_targets and morphology == 'V':
                    reason_parts.append("Targets lower body (ideal for V-shape)")
                elif exercise.target.lower() in upper_targets and morphology == 'A':
                    reason_parts.append("Targets upper body (ideal for A-shape)")
            
            # Raison objectif
            if goal:
                if goal == "weight_loss" and exercise.type.lower() == "cardio":
                    reason_parts.append("Cardio for weight loss")
                elif goal == "muscle_gain" and exercise.type.lower() == "strength":
                    reason_parts.append("Strength training for muscle gain")
            
            # Raison équipement
            if equipment_list and exercise.equipment.lower() in [eq.lower() for eq in equipment_list]:
                reason_parts.append("Uses available equipment")
            
            reason = "; ".join(reason_parts) if reason_parts else f"Score: {score:.1f}"
            
            recommendations.append(RecommendedExercise(
                exercise=exercise,
                score=round(score, 2),
                reason=reason
            ))
        
        # Compter total évalué (approximation)
        from app.services.exercise_service import _load_exercises
        total_evaluated = len(_load_exercises())
        
        return RecommendationResponse(
            morphology=morphology,
            goal=goal,
            user_level=user_level,
            recommendations=recommendations,
            summary=RecommendationSummary(**summary_data),
            total_exercises_evaluated=total_evaluated
        )
        
    except Exception as e:
        logger.error(f"Erreur lors de la génération de recommandations: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la génération de recommandations: {str(e)}"
        )


@router.post("/recommendations/generate", response_model=RecommendationResponse)
async def generate_recommendations(request: GenerateRecommendationRequest):
    """
    Génère des recommandations d'exercices via POST (pour requêtes complexes).
    
    Utile quand on veut passer plusieurs équipements ou paramètres complexes.
    """
    # Valider morphologie
    if request.morphology.upper() not in ['V', 'A', 'H', 'X', 'O']:
        raise HTTPException(
            status_code=400,
            detail=f"Morphology invalide: {request.morphology}. Doit être V, A, H, X, ou O"
        )
    
    morphology = request.morphology.upper()
    
    try:
        # Obtenir recommandations
        scored_exercises = recommend_exercises(
            morphology=morphology,
            goal=request.goal,
            user_level=request.user_level,
            equipment_available=request.equipment_available,
            limit=request.limit,
            min_score=request.min_score
        )
        
        # Générer résumé
        summary_data = get_recommendation_summary(morphology, request.goal)
        
        # Formater réponse
        recommendations = []
        for exercise, score in scored_exercises:
            reason = f"Score: {score:.1f} (morphology match + goal alignment)"
            recommendations.append(RecommendedExercise(
                exercise=exercise,
                score=round(score, 2),
                reason=reason
            ))
        
        from app.services.exercise_service import _load_exercises
        total_evaluated = len(_load_exercises())
        
        return RecommendationResponse(
            morphology=morphology,
            goal=request.goal,
            user_level=request.user_level,
            recommendations=recommendations,
            summary=RecommendationSummary(**summary_data),
            total_exercises_evaluated=total_evaluated
        )
        
    except Exception as e:
        logger.error(f"Erreur lors de la génération de recommandations: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la génération de recommandations: {str(e)}"
        )

