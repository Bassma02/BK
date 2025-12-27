"""
Service de recommandation d'exercices basé sur morphologie et objectifs.

Approche : Règles déterministes + scoring (pas de ML pour les recommandations).
"""
from typing import List, Optional, Dict, Tuple
from app.services.exercise_service import _load_exercises
from app.schemas.exercise import Exercise
from app.utils.exercise_media import enrich_exercise_with_media
import logging

logger = logging.getLogger(__name__)


# Mapping morphologie → groupes musculaires ciblés (priorité)
# Basé sur les targets réels du dataset: abs, glutes, quads, hamstrings, calves, chest, shoulders, back, biceps, triceps, lats, etc.
MORPHOLOGY_TARGETS = {
    "V": {
        "primary": ["glutes", "quads", "hamstrings", "calves", "upper legs"],
        "secondary": ["abs", "waist"],
        "avoid": ["pectorals", "delts", "biceps", "triceps", "chest", "shoulders"]  # Déjà fort
    },
    "A": {
        "primary": ["pectorals", "delts", "biceps", "triceps", "lats", "upper back", "chest", "shoulders", "upper arms"],
        "secondary": ["abs", "waist"],
        "avoid": ["glutes", "quads", "hamstrings", "upper legs"]  # Déjà fort
    },
    "H": {
        "primary": ["abs", "waist"],
        "secondary": ["chest", "shoulders", "glutes", "quads"],
        "avoid": []
    },
    "X": {
        "primary": ["abs", "waist"],
        "secondary": ["chest", "shoulders", "back", "glutes", "quads"],
        "avoid": []
    },
    "O": {
        "primary": ["abs", "waist"],
        "secondary": ["glutes", "quads"],
        "avoid": []
    }
}

# Mapping objectif → bonus pour types d'exercices
GOAL_BONUSES = {
    "weight_loss": {
        "type_bonus": {"cardio": 50, "core": 20, "strength": 10},
        "goal_tag_bonus": {"weight_loss": 30, "cardio": 25, "fat_burning": 20}
    },
    "muscle_gain": {
        "type_bonus": {"strength": 50, "hypertrophy": 40, "core": 10},
        "goal_tag_bonus": {"muscle_gain": 30, "strength": 25, "hypertrophy": 20}
    },
    "maintenance": {
        "type_bonus": {"strength": 30, "core": 20, "cardio": 15},
        "goal_tag_bonus": {"general_fitness": 20, "maintenance": 15}
    },
    "endurance": {
        "type_bonus": {"cardio": 50, "endurance": 40, "core": 10},
        "goal_tag_bonus": {"endurance": 30, "cardio": 25, "stamina": 20}
    }
}


def compute_exercise_score(
    exercise: Dict,
    morphology: str,
    goal: Optional[str] = None,
    user_level: Optional[str] = None,
    equipment_available: Optional[List[str]] = None
) -> float:
    """
    Calcule un score de pertinence pour un exercice.
    
    Args:
        exercise: Dict avec données de l'exercice
        morphology: Type de morphologie (V/A/H/X/O)
        goal: Objectif utilisateur (weight_loss, muscle_gain, etc.)
        user_level: Niveau utilisateur (beginner, intermediate, advanced)
        equipment_available: Liste d'équipements disponibles
    
    Returns:
        Score de pertinence (0-200+)
    """
    score = 0.0
    
    # Base score selon morphologie
    if morphology in MORPHOLOGY_TARGETS:
        targets_config = MORPHOLOGY_TARGETS[morphology]
        exercise_target = exercise.get('target', '').lower()
        exercise_body_part = exercise.get('bodyPart', '').lower()
        
        # Primary targets: +80 points
        primary_lower = [t.lower() for t in targets_config['primary']]
        if exercise_target in primary_lower:
            score += 80
        elif exercise_body_part in primary_lower:
            score += 70
        
        # Secondary targets: +40 points
        secondary_lower = [t.lower() for t in targets_config['secondary']]
        if exercise_target in secondary_lower:
            score += 40
        elif exercise_body_part in secondary_lower:
            score += 30
        
        # Avoid targets: -30 points (mais pas 0, juste pénalisé)
        avoid_lower = [t.lower() for t in targets_config.get('avoid', [])]
        if exercise_target in avoid_lower or exercise_body_part in avoid_lower:
            score -= 30
    
    # Bonus selon objectif
    if goal and goal in GOAL_BONUSES:
        goal_config = GOAL_BONUSES[goal]
        exercise_type = exercise.get('type', '').lower()
        exercise_goal_tags = [tag.lower() for tag in exercise.get('goal_tags', [])]
        
        # Type bonus
        if exercise_type in goal_config['type_bonus']:
            score += goal_config['type_bonus'][exercise_type]
        
        # Goal tag bonus
        for tag, bonus in goal_config['goal_tag_bonus'].items():
            if tag.lower() in exercise_goal_tags:
                score += bonus
                break  # Un seul tag bonus
    
    # Bonus équipement disponible
    if equipment_available:
        exercise_equipment = exercise.get('equipment', '').lower()
        if exercise_equipment in [eq.lower() for eq in equipment_available]:
            score += 15
        elif exercise_equipment == 'body weight':
            score += 10  # Toujours disponible
    
    # Bonus niveau utilisateur
    if user_level:
        level_lower = user_level.lower()
        level_min = exercise.get('level_min', '').lower()
        level_max = exercise.get('level_max', '').lower()
        
        if level_lower == level_min or level_lower == level_max:
            score += 20
        elif level_min == 'beginner' and level_lower in ['intermediate', 'advanced']:
            score += 10  # Peut progresser
        elif level_max == 'advanced' and level_lower == 'beginner':
            score -= 20  # Trop difficile
    
    # Bonus exercices core pour toutes morphologies
    if exercise.get('type', '').lower() == 'core':
        score += 10
    
    # S'assurer que le score est >= 0
    return max(0.0, score)


def recommend_exercises(
    morphology: str,
    goal: Optional[str] = None,
    user_level: Optional[str] = None,
    equipment_available: Optional[List[str]] = None,
    limit: int = 10,
    min_score: float = 20.0
) -> List[Tuple[Exercise, float]]:
    """
    Recommande des exercices basés sur morphologie et objectifs.
    
    Args:
        morphology: Type de morphologie (V/A/H/X/O)
        goal: Objectif utilisateur (weight_loss, muscle_gain, maintenance, endurance)
        user_level: Niveau utilisateur (beginner, intermediate, advanced)
        equipment_available: Liste d'équipements disponibles
        limit: Nombre d'exercices à retourner
        min_score: Score minimum pour inclure un exercice
    
    Returns:
        Liste de tuples (Exercise, score) triés par score décroissant
    """
    if morphology not in ['V', 'A', 'H', 'X', 'O']:
        logger.warning(f"Morphology invalide: {morphology}, utilisation de 'H' par défaut")
        morphology = 'H'
    
    # Charger tous les exercices
    all_exercises = _load_exercises()
    
    # Scorer chaque exercice
    scored_exercises = []
    for ex_dict in all_exercises:
        try:
            score = compute_exercise_score(
                ex_dict,
                morphology,
                goal,
                user_level,
                equipment_available
            )
            
            if score >= min_score:
                # Enrich with mediaUrl before creating Exercise object
                enriched = enrich_exercise_with_media(ex_dict)
                exercise = Exercise(**enriched)
                scored_exercises.append((exercise, score))
        except Exception as e:
            logger.warning(f"Erreur lors du scoring de l'exercice {ex_dict.get('id')}: {e}")
            continue
    
    # Trier par score décroissant
    scored_exercises.sort(key=lambda x: x[1], reverse=True)
    
    # Retourner top N
    return scored_exercises[:limit]


def get_recommendation_summary(
    morphology: str,
    goal: Optional[str] = None
) -> Dict[str, str]:
    """
    Génère un résumé textuel des recommandations.
    
    Args:
        morphology: Type de morphologie
        goal: Objectif utilisateur
    
    Returns:
        Dict avec summary et focus_areas
    """
    morphology_names = {
        "V": "V-shaped (inverted triangle)",
        "A": "A-shaped (pear)",
        "H": "H-shaped (rectangle)",
        "X": "X-shaped (hourglass)",
        "O": "O-shaped (apple)"
    }
    
    morphology_name = morphology_names.get(morphology, morphology)
    
    if morphology == "V":
        focus = "Focus on lower body exercises (glutes, quads, hamstrings) to balance your proportions"
    elif morphology == "A":
        focus = "Focus on upper body exercises (chest, shoulders, back, arms) to balance your proportions"
    elif morphology == "H":
        focus = "Focus on creating curves with targeted exercises (core, obliques)"
    elif morphology == "X":
        focus = "Maintain your balanced proportions with full-body exercises"
    elif morphology == "O":
        focus = "Focus on core strength and overall body toning"
    else:
        focus = "Focus on balanced full-body training"
    
    goal_text = ""
    if goal == "weight_loss":
        goal_text = " Combine with cardio exercises for optimal weight loss."
    elif goal == "muscle_gain":
        goal_text = " Prioritize strength training with progressive overload."
    elif goal == "endurance":
        goal_text = " Include cardiovascular and functional training."
    
    summary = f"For your {morphology_name} body type: {focus}.{goal_text}"
    
    return {
        "summary": summary,
        "focus_areas": MORPHOLOGY_TARGETS.get(morphology, {}).get("primary", [])
    }

