"""
Endpoints pour les exercices
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from app.services.exercise_service import get_exercises, get_exercise_by_id
from app.schemas.exercise import ExerciseListResponse, ExerciseDetailResponse, Exercise
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/exercises", response_model=ExerciseListResponse)
async def list_exercises(
    type: Optional[str] = Query(None, description="Type d'exercice (strength, cardio, core, etc.)"),
    target: Optional[str] = Query(None, description="Groupe musculaire ciblé (abs, chest, legs, etc.)"),
    equipment: Optional[str] = Query(None, description="Équipement nécessaire (body weight, dumbbell, etc.)"),
    body_part: Optional[str] = Query(None, description="Partie du corps (waist, chest, legs, etc.)"),
    goal_tag: Optional[str] = Query(None, description="Tag d'objectif (core_strength, weight_loss, etc.)"),
    level: Optional[str] = Query(None, description="Niveau (beginner, intermediate, advanced)"),
    limit: int = Query(20, ge=1, le=100, description="Nombre d'exercices par page"),
    offset: int = Query(0, ge=0, description="Offset pour pagination")
):
    """
    Liste les exercices disponibles avec filtres optionnels.
    
    **Filtres disponibles** :
    - `type`: Type d'exercice (strength, cardio, core, etc.)
    - `target`: Groupe musculaire ciblé (abs, chest, legs, etc.)
    - `equipment`: Équipement nécessaire (body weight, dumbbell, etc.)
    - `body_part`: Partie du corps (waist, chest, legs, etc.)
    - `goal_tag`: Tag d'objectif (core_strength, weight_loss, etc.)
    - `level`: Niveau (beginner, intermediate, advanced)
    
    **Pagination** :
    - `limit`: Nombre d'exercices par page (1-100, défaut: 20)
    - `offset`: Offset pour pagination (défaut: 0)
    """
    try:
        exercises, total = get_exercises(
            type=type,
            target=target,
            equipment=equipment,
            body_part=body_part,
            goal_tag=goal_tag,
            level=level,
            limit=limit,
            offset=offset
        )
        
        return ExerciseListResponse(
            total=total,
            limit=limit,
            offset=offset,
            exercises=exercises
        )
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des exercices : {e}")
        raise HTTPException(status_code=500, detail=f"Erreur lors de la récupération des exercices : {str(e)}")


@router.get("/exercises/{exercise_id}", response_model=ExerciseDetailResponse)
async def get_exercise(exercise_id: str):
    """
    Récupère un exercice par son ID.
    
    - **exercise_id**: ID de l'exercice (ex: exdb_0001)
    """
    try:
        exercise = get_exercise_by_id(exercise_id)
        
        if exercise is None:
            raise HTTPException(status_code=404, detail=f"Exercice non trouvé : {exercise_id}")
        
        return ExerciseDetailResponse(exercise=exercise)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la récupération de l'exercice {exercise_id} : {e}")
        raise HTTPException(status_code=500, detail=f"Erreur lors de la récupération de l'exercice : {str(e)}")

