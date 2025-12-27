"""
Service pour gérer les exercices
"""
import json
import os
from pathlib import Path
from typing import List, Optional, Dict, Any
from app.core.config import settings
from app.core.exceptions import AnalysisError
from app.schemas.exercise import Exercise
from app.utils.exercise_media import enrich_exercise_with_media
import logging

logger = logging.getLogger(__name__)

# Chemin vers le fichier exercises.json
# Depuis backend/app/services/exercise_service.py, remonter à la racine du projet
# backend/app/services/ -> backend/app/ -> backend/ -> racine/ -> data-pipeline/...
_backend_dir = Path(__file__).parent.parent.parent  # backend/
_project_root = _backend_dir.parent  # bodyfit_ai_new/
EXERCISES_FILE = _project_root / "data-pipeline" / "data" / "enriched" / "exercises.json"

# Fallback: si le fichier n'existe pas, essayer depuis le répertoire de travail actuel
if not EXERCISES_FILE.exists():
    # Essayer depuis le répertoire de travail (quand le serveur est lancé depuis backend/)
    cwd = Path(os.getcwd())
    if cwd.name == "backend":
        # On est dans backend/, remonter d'un niveau
        fallback_file = cwd.parent / "data-pipeline" / "data" / "enriched" / "exercises.json"
        if fallback_file.exists():
            EXERCISES_FILE = fallback_file

# Cache pour les exercices (chargé une seule fois)
_exercises_cache: Optional[List[Dict[str, Any]]] = None


def _load_exercises() -> List[Dict[str, Any]]:
    """
    Charge les exercices depuis le fichier JSON.
    Utilise un cache pour éviter de recharger à chaque requête.
    """
    global _exercises_cache
    
    if _exercises_cache is not None:
        return _exercises_cache
    
    if not EXERCISES_FILE.exists():
        logger.error(f"Fichier exercises.json introuvable : {EXERCISES_FILE}")
        raise AnalysisError(f"Base de données d'exercices introuvable : {EXERCISES_FILE}")
    
    try:
        with open(EXERCISES_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            _exercises_cache = data.get('exercises', [])
            logger.info(f"Chargé {len(_exercises_cache)} exercices depuis {EXERCISES_FILE}")
            return _exercises_cache
    except json.JSONDecodeError as e:
        logger.error(f"Erreur de parsing JSON : {e}")
        raise AnalysisError(f"Erreur lors du chargement des exercices : {e}")
    except Exception as e:
        logger.error(f"Erreur lors du chargement des exercices : {e}")
        raise AnalysisError(f"Erreur lors du chargement des exercices : {e}")


def get_exercises(
    type: Optional[str] = None,
    target: Optional[str] = None,
    equipment: Optional[str] = None,
    body_part: Optional[str] = None,
    goal_tag: Optional[str] = None,
    level: Optional[str] = None,
    limit: int = 20,
    offset: int = 0
) -> tuple[List[Exercise], int]:
    """
    Récupère les exercices avec filtres optionnels.
    
    Args:
        type: Type d'exercice (strength, cardio, core, etc.)
        target: Groupe musculaire ciblé (abs, chest, legs, etc.)
        equipment: Équipement nécessaire (body weight, dumbbell, etc.)
        body_part: Partie du corps (waist, chest, legs, etc.)
        goal_tag: Tag d'objectif (core_strength, weight_loss, etc.)
        level: Niveau (beginner, intermediate, advanced)
        limit: Nombre d'exercices à retourner
        offset: Offset pour pagination
    
    Returns:
        Tuple (liste d'exercices, total)
    """
    exercises_data = _load_exercises()
    
    # Filtrer les exercices
    filtered = exercises_data
    
    if type:
        filtered = [e for e in filtered if e.get('type', '').lower() == type.lower()]
    
    if target:
        filtered = [e for e in filtered if e.get('target', '').lower() == target.lower()]
    
    if equipment:
        filtered = [e for e in filtered if e.get('equipment', '').lower() == equipment.lower()]
    
    if body_part:
        filtered = [e for e in filtered if e.get('bodyPart', '').lower() == body_part.lower()]
    
    if goal_tag:
        filtered = [e for e in filtered if goal_tag.lower() in [tag.lower() for tag in e.get('goal_tags', [])]]
    
    if level:
        filtered = [e for e in filtered 
                   if (e.get('level_min', '').lower() == level.lower() or 
                       e.get('level_max', '').lower() == level.lower() or
                       (e.get('level_min', '').lower() == 'beginner' and level.lower() == 'beginner') or
                       (e.get('level_max', '').lower() == 'advanced' and level.lower() == 'advanced'))]
    
    total = len(filtered)
    
    # Pagination
    paginated = filtered[offset:offset + limit]
    
    # Enrich with mediaUrl and convert to Exercise objects
    exercises = []
    for ex_data in paginated:
        enriched = enrich_exercise_with_media(ex_data)
        exercises.append(Exercise(**enriched))
    
    return exercises, total


def get_exercise_by_id(exercise_id: str) -> Optional[Exercise]:
    """
    Récupère un exercice par son ID.
    
    Args:
        exercise_id: ID de l'exercice
    
    Returns:
        Exercise ou None si non trouvé
    """
    exercises_data = _load_exercises()
    
    for ex in exercises_data:
        if ex.get('id') == exercise_id:
            # Enrich with mediaUrl
            enriched = enrich_exercise_with_media(ex)
            return Exercise(**enriched)
    
    return None

