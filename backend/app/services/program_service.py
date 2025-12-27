"""
Service de génération de programmes d'entraînement hebdomadaires.

Génère un programme structuré basé sur:
- Stratégie d'entraînement
- Profil utilisateur
- Base d'exercices disponible
"""
from typing import List, Dict, Set, Optional, Tuple
from app.schemas.strategy import StrategyResult, UserProfileForStrategy, MorphologyInput
from app.schemas.program import SessionPlan, ExercisePrescription, WeeklyProgram
from app.services.exercise_service import _load_exercises
from app.schemas.exercise import Exercise
from app.utils.exercise_media import resolve_exercise_media_url
import logging

logger = logging.getLogger(__name__)

# Warm-up et cool-down exercices (toujours disponibles)
# Structure: {"name": str, "target": str, "type": str, "duration": int}
WARMUP_EXERCISES = [
    {"name": "Light jogging in place", "target": "cardiovascular system", "type": "cardio", "duration": 60},
    {"name": "Arm circles", "target": "delts", "type": "core", "duration": 30},
    {"name": "Leg swings", "target": "hamstrings", "type": "core", "duration": 30},
    {"name": "Neck rotations", "target": "neck", "type": "core", "duration": 20},
    {"name": "Shoulder rolls", "target": "delts", "type": "core", "duration": 20},
    {"name": "Hip circles", "target": "glutes", "type": "core", "duration": 30},
]

COOLDOWN_EXERCISES = [
    {"name": "Static stretching - hamstrings", "target": "hamstrings", "type": "core", "duration": 30},
    {"name": "Static stretching - quadriceps", "target": "quads", "type": "core", "duration": 30},
    {"name": "Static stretching - shoulders", "target": "delts", "type": "core", "duration": 30},
    {"name": "Deep breathing", "target": "cardiovascular system", "type": "core", "duration": 60},
    {"name": "Calf stretch", "target": "calves", "type": "core", "duration": 30},
    {"name": "Back stretch", "target": "spine", "type": "core", "duration": 30},
]


def _is_exercise_safe_for_injuries(exercise: Dict, injuries: List[str]) -> bool:
    """Vérifie si un exercice est sûr compte tenu des blessures."""
    if not injuries:
        return True
    
    contraindications = exercise.get("contraindications", {})
    if not contraindications:
        return True
    
    injury_lower = [i.lower() for i in injuries]
    
    # Vérifier chaque blessure
    if "knees" in injury_lower and contraindications.get("knee", False):
        return False
    if "back" in injury_lower and contraindications.get("back", False):
        return False
    if "shoulders" in injury_lower and contraindications.get("shoulder", False):
        return False
    
    return True


def _matches_equipment(exercise: Dict, equipment_available: str) -> bool:
    """Vérifie si l'exercice correspond à l'équipement disponible."""
    exercise_equipment = exercise.get("equipment", "").lower()
    
    if equipment_available == "none":
        return exercise_equipment == "body weight"
    elif equipment_available == "bodyweight":
        return exercise_equipment == "body weight"
    elif equipment_available == "dumbbells":
        return exercise_equipment in ["body weight", "dumbbell", "dumbbells"]
    elif equipment_available == "gym":
        return True  # Tous les équipements disponibles
    
    return False


def _matches_impact_level(exercise: Dict, impact_level: str) -> bool:
    """Vérifie si l'exercice correspond au niveau d'impact requis."""
    exercise_impact = exercise.get("impact", "medium").lower()
    
    if impact_level == "low":
        return exercise_impact == "low"
    elif impact_level == "medium":
        return exercise_impact in ["low", "medium"]
    else:  # high
        return True  # Tous les impacts acceptés


def _matches_fitness_level(exercise: Dict, fitness_level: str) -> bool:
    """Vérifie si l'exercice correspond au niveau de fitness."""
    level_min = exercise.get("level_min", "").lower()
    level_max = exercise.get("level_max", "").lower()
    
    if fitness_level == "beginner":
        return level_min == "beginner" or (not level_min and not level_max)
    elif fitness_level == "intermediate":
        return level_min in ["beginner", "intermediate"] or level_max in ["intermediate", "advanced"]
    else:  # advanced
        return level_max == "advanced" or (not level_min and not level_max)


def _categorize_exercise(exercise: Dict) -> Tuple[str, str]:
    """
    Catégorise un exercice en type de focus.
    Returns: (category, reason)
    """
    exercise_type = exercise.get("type", "").lower()
    target = exercise.get("target", "").lower()
    body_part = exercise.get("bodyPart", "").lower()
    
    # Cardio
    if exercise_type == "cardio" or "cardiovascular" in target:
        return ("cardio", f"Cardio exercise ({exercise_type})")
    
    # Core
    if exercise_type == "core" or target in ["abs", "obliques"] or body_part == "waist":
        return ("core", f"Core exercise (target: {target})")
    
    # Upper body
    upper_targets = ["pectorals", "delts", "biceps", "triceps", "lats", "upper back", "traps", "chest", "shoulders", "upper arms"]
    if target in upper_targets or body_part in ["chest", "shoulders", "upper arms", "back"]:
        return ("upper_body", f"Upper body exercise (target: {target})")
    
    # Lower body
    lower_targets = ["glutes", "quads", "hamstrings", "calves", "adductors", "abductors"]
    if target in lower_targets or body_part in ["upper legs", "lower legs"]:
        return ("lower_body", f"Lower body exercise (target: {target})")
    
    # Default: core
    return ("core", f"General exercise (type: {exercise_type})")


def _score_exercise_for_strategy(
    exercise: Dict,
    strategy: StrategyResult,
    category: str
) -> float:
    """Score un exercice selon la stratégie."""
    score = 0.0
    
    focus_dist = strategy.focus_distribution
    
    # Score selon catégorie
    if category == "cardio":
        score += focus_dist.cardio_pct
    elif category == "upper_body":
        score += focus_dist.upper_body_pct
    elif category == "lower_body":
        score += focus_dist.lower_body_pct
    elif category == "core":
        score += focus_dist.core_pct
    
    # Bonus selon strategy_type
    exercise_type = exercise.get("type", "").lower()
    goal_tags = [tag.lower() for tag in exercise.get("goal_tags", [])]
    
    if strategy.strategy_type == "fat_loss":
        if exercise_type == "cardio" or "fat_loss" in goal_tags:
            score += 20.0
    elif strategy.strategy_type == "strength":
        if exercise_type == "strength" or "hypertrophy" in goal_tags:
            score += 20.0
    elif strategy.strategy_type == "recovery":
        if "conditioning" in goal_tags or exercise_type == "core":
            score += 15.0
    
    return score


def _generate_exercise_prescription(
    exercise: Dict,
    strategy: StrategyResult,
    category: str,
    reason: str
) -> ExercisePrescription:
    """Génère une prescription d'exercice."""
    intensity_profile = exercise.get("intensity_profile", {})
    rep_ranges = intensity_profile.get("rep_ranges", [])
    rest_seconds_list = intensity_profile.get("rest_seconds", [30])
    
    # Déterminer sets/reps/duration selon type
    sets = None
    reps = None
    duration_seconds = None
    
    exercise_type = exercise.get("type", "").lower()
    
    if exercise_type == "cardio":
        # Cardio: durée en secondes
        if strategy.intensity_level == "low":
            duration_seconds = 180  # 3 min
        elif strategy.intensity_level == "moderate":
            duration_seconds = 300  # 5 min
        else:  # high
            duration_seconds = 420  # 7 min
    else:
        # Strength/Core: sets et reps
        if strategy.intensity_level == "low":
            sets = 2
            reps = rep_ranges[0] if rep_ranges else 10
        elif strategy.intensity_level == "moderate":
            sets = 3
            reps = rep_ranges[1] if len(rep_ranges) > 1 else (rep_ranges[0] if rep_ranges else 12)
        else:  # high
            sets = 4
            reps = rep_ranges[-1] if rep_ranges else 15
    
    rest_seconds = rest_seconds_list[0] if rest_seconds_list else 30
    
    # Resolve media URL for the exercise
    gif_url = None
    if isinstance(exercise.get("source"), dict):
        gif_url = exercise["source"].get("gifUrl")
    media_url = resolve_exercise_media_url(exercise, gif_url)
    
    return ExercisePrescription(
        exercise_id=exercise.get("id", ""),
        exercise_name=exercise.get("name", ""),
        target=exercise.get("target", ""),
        body_part=exercise.get("bodyPart", ""),
        equipment=exercise.get("equipment", ""),
        mediaUrl=media_url,
        sets=sets,
        reps=reps,
        duration_seconds=duration_seconds,
        rest_seconds=rest_seconds,
        reason=reason
    )


def generate_weekly_program(
    profile: UserProfileForStrategy,
    strategy: StrategyResult,
    morphology_result: MorphologyInput
) -> WeeklyProgram:
    """
    Génère un programme hebdomadaire basé sur la stratégie.
    
    Args:
        profile: Profil utilisateur
        strategy: Stratégie d'entraînement
        morphology_result: Résultat morphologie (pour logging)
    
    Returns:
        WeeklyProgram avec sessions structurées
    """
    # Charger tous les exercices
    all_exercises = _load_exercises()
    
    # ===== FILTRAGE HARD =====
    filtered_exercises = []
    for ex in all_exercises:
        # Équipement
        if not _matches_equipment(ex, profile.equipment_available):
            continue
        
        # Blessures
        if not _is_exercise_safe_for_injuries(ex, profile.injuries):
            continue
        
        # Impact
        if not _matches_impact_level(ex, strategy.impact_level):
            continue
        
        # Niveau fitness
        if not _matches_fitness_level(ex, profile.fitness_level):
            continue
        
        filtered_exercises.append(ex)
    
    logger.info(f"Filtered {len(filtered_exercises)} exercises from {len(all_exercises)} (equipment, injuries, impact, level)")
    
    if len(filtered_exercises) < 10:
        logger.warning("Very few exercises after filtering, using fallback")
        # Fallback: utiliser exercices bodyweight seulement
        filtered_exercises = [ex for ex in all_exercises if ex.get("equipment", "").lower() == "body weight"]
    
    # ===== CATÉGORISATION ET SCORING =====
    scored_exercises: List[Tuple[Dict, float, str, str]] = []
    for ex in filtered_exercises:
        category, category_reason = _categorize_exercise(ex)
        score = _score_exercise_for_strategy(ex, strategy, category)
        scored_exercises.append((ex, score, category, category_reason))
    
    # Trier par score
    scored_exercises.sort(key=lambda x: x[1], reverse=True)
    
    # ===== GÉNÉRATION DES SESSIONS =====
    sessions_per_week = strategy.recommended_frequency
    minutes_per_session = strategy.recommended_session_duration_min
    
    # Déterminer type de split
    if sessions_per_week <= 3 or profile.fitness_level == "beginner":
        # Full body sessions
        session_types = ["full_body"] * sessions_per_week
    elif sessions_per_week == 4:
        # Split: upper, lower, full, core/cardio
        session_types = ["upper_body", "lower_body", "full_body", "core"]
    else:  # 5-6 sessions
        # Split plus poussé
        session_types = ["upper_body", "lower_body", "upper_body", "lower_body", "core", "cardio"][:sessions_per_week]
    
    week_plan: List[SessionPlan] = []
    used_exercise_ids: Set[str] = set()
    
    for day_idx, session_type in enumerate(session_types, start=1):
        # Sélectionner exercices pour cette session
        session_exercises: List[Tuple[Dict, str, str]] = []
        
        # Calculer nombre d'exercices selon durée
        # Warm-up: 2-4 (2-3 min)
        # Main: 5-8 (selon durée)
        # Cool-down: 2-4 (2-3 min)
        warmup_count = 2
        main_count = min(8, max(5, minutes_per_session // 8))
        cooldown_count = 2
        
        # Warm-up
        warmup_prescriptions = []
        for i in range(warmup_count):
            warmup_ex = WARMUP_EXERCISES[i % len(WARMUP_EXERCISES)]
            # Resolve media URL for warm-up exercise
            warmup_ex_data = {"target": warmup_ex["target"], "bodyPart": "full"}
            warmup_media_url = resolve_exercise_media_url(warmup_ex_data, None)
            
            warmup_prescriptions.append(ExercisePrescription(
                exercise_id=f"warmup_{i}",
                exercise_name=warmup_ex["name"],
                target=warmup_ex["target"],
                body_part="full",
                equipment="body weight",
                mediaUrl=warmup_media_url,
                duration_seconds=warmup_ex["duration"],
                rest_seconds=10,
                reason="Warm-up exercise"
            ))
        
        # Main workout
        main_prescriptions = []
        exercises_by_category = {
            "cardio": [],
            "upper_body": [],
            "lower_body": [],
            "core": []
        }
        
        # Grouper exercices par catégorie
        for ex, score, category, reason in scored_exercises:
            if ex.get("id") not in used_exercise_ids:
                exercises_by_category[category].append((ex, score, reason))
        
        # Sélectionner selon session_type
        if session_type == "full_body":
            # Mélange équilibré
            target_categories = ["upper_body", "lower_body", "core"]
            if strategy.focus_distribution.cardio_pct > 20:
                target_categories.append("cardio")
        elif session_type == "upper_body":
            target_categories = ["upper_body", "core"]
        elif session_type == "lower_body":
            target_categories = ["lower_body", "core"]
        elif session_type == "core":
            target_categories = ["core"]
        elif session_type == "cardio":
            target_categories = ["cardio"]
        else:  # mixed
            target_categories = ["upper_body", "lower_body", "core", "cardio"]
        
        # Sélectionner exercices
        selected = []
        for category in target_categories:
            available = exercises_by_category.get(category, [])
            if available:
                # Prendre top 2-3 de chaque catégorie
                count = max(1, main_count // len(target_categories))
                selected.extend(available[:count])
        
        # Trier par score et prendre top N
        selected.sort(key=lambda x: x[1], reverse=True)
        selected = selected[:main_count]
        
        # Générer prescriptions
        for ex, score, reason in selected:
            category, _ = _categorize_exercise(ex)
            prescription = _generate_exercise_prescription(ex, strategy, category, reason)
            main_prescriptions.append(prescription)
            used_exercise_ids.add(ex.get("id"))
        
        # Cool-down
        cooldown_prescriptions = []
        for i in range(cooldown_count):
            cooldown_ex = COOLDOWN_EXERCISES[i % len(COOLDOWN_EXERCISES)]
            # Resolve media URL for cool-down exercise
            cooldown_ex_data = {"target": cooldown_ex["target"], "bodyPart": "full"}
            cooldown_media_url = resolve_exercise_media_url(cooldown_ex_data, None)
            
            cooldown_prescriptions.append(ExercisePrescription(
                exercise_id=f"cooldown_{day_idx}_{i}",
                exercise_name=cooldown_ex["name"],
                target=cooldown_ex["target"],
                body_part="full",
                equipment="body weight",
                mediaUrl=cooldown_media_url,
                duration_seconds=cooldown_ex.get("duration", 30),
                rest_seconds=0,
                reason="Cool-down exercise"
            ))
        
        # Estimer durée
        warmup_time = sum(w.duration_seconds or 60 for w in warmup_prescriptions)
        main_time = sum(
            (m.duration_seconds or ((m.reps or 10) * (m.sets or 3) * 2)) + m.rest_seconds
            for m in main_prescriptions
        )
        cooldown_time = sum(c.duration_seconds or 60 for c in cooldown_prescriptions)
        estimated_duration = (warmup_time + main_time + cooldown_time) // 60
        
        session = SessionPlan(
            day=day_idx,
            session_type=session_type,
            warm_up=warmup_prescriptions,
            main_workout=main_prescriptions,
            cool_down=cooldown_prescriptions,
            estimated_duration_min=max(minutes_per_session - 5, estimated_duration)
        )
        week_plan.append(session)
    
    total_exercises = len(used_exercise_ids)
    
    logger.info(
        f"Generated program: {sessions_per_week} sessions/week, "
        f"{total_exercises} unique exercises, {minutes_per_session}min/session"
    )
    
    return WeeklyProgram(
        sessions_per_week=sessions_per_week,
        minutes_per_session=minutes_per_session,
        week_plan=week_plan,
        total_exercises=total_exercises
    )

