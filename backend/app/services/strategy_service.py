"""
Service de stratégie d'entraînement - Moteur de règles.

Décide la stratégie d'entraînement basée sur:
- Profil utilisateur (goal, level, age, injuries)
- BMI
- Morphologie (modulateur, pas driver principal)
"""
from typing import Dict, List, Tuple
from app.schemas.strategy import (
    UserProfileForStrategy,
    MorphologyInput,
    BMIInfo,
    StrategyResult,
    FocusDistribution
)
import logging

logger = logging.getLogger(__name__)


def compute_training_strategy(
    profile: UserProfileForStrategy,
    bmi_info: BMIInfo,
    morphology_result: MorphologyInput
) -> StrategyResult:
    """
    Calcule la stratégie d'entraînement basée sur des règles.
    
    Priorités:
    1. Safety (injuries, age) - override tout
    2. main_goal - détermine strategy_type
    3. fitness_level - ajuste intensity
    4. BMI - influence impact
    5. Morphology - modulateur leger (+/-15-25%)
    
    Args:
        profile: Profil utilisateur
        bmi_info: Informations BMI
        morphology_result: Résultat morphologie ML
    
    Returns:
        StrategyResult avec stratégie et rationale
    """
    rationale: List[str] = []
    
    # ===== STEP 1: SAFETY OVERRIDES =====
    impact_level = "high"
    intensity_level = "moderate"
    
    # Vérifier blessures
    has_knee_injury = "knees" in [i.lower() for i in profile.injuries]
    has_back_injury = "back" in [i.lower() for i in profile.injuries]
    has_shoulder_injury = "shoulders" in [i.lower() for i in profile.injuries]
    
    if has_knee_injury or has_back_injury or has_shoulder_injury:
        impact_level = "low"
        rationale.append(f"Low impact required due to injuries: {', '.join(profile.injuries)}")
    
    # Vérifier âge
    if profile.age >= 50:
        if impact_level == "high":
            impact_level = "medium"
        intensity_level = "low" if intensity_level == "high" else intensity_level
        rationale.append(f"Age {profile.age} requires lower intensity and impact")
    
    # ===== STEP 2: MAIN GOAL -> STRATEGY TYPE =====
    if profile.main_goal == "fat_loss":
        strategy_type = "fat_loss"
        base_cardio = 50.0
        base_upper = 20.0
        base_lower = 20.0
        base_core = 10.0
        rationale.append("Goal: fat_loss -> High cardio focus")
    elif profile.main_goal == "muscle_gain":
        strategy_type = "strength"
        base_cardio = 10.0
        base_upper = 35.0
        base_lower = 35.0
        base_core = 20.0
        rationale.append("Goal: muscle_gain -> Strength training focus")
    elif profile.main_goal == "return_to_sport":
        strategy_type = "recovery"
        base_cardio = 30.0
        base_upper = 25.0
        base_lower = 25.0
        base_core = 20.0
        rationale.append("Goal: return_to_sport -> Balanced recovery approach")
    else:  # health
        strategy_type = "balanced"
        base_cardio = 30.0
        base_upper = 25.0
        base_lower = 25.0
        base_core = 20.0
        rationale.append("Goal: health -> Balanced approach")
    
    # ===== STEP 3: FITNESS LEVEL -> INTENSITY =====
    if profile.fitness_level == "beginner":
        if intensity_level == "high":
            intensity_level = "moderate"
        rationale.append("Beginner level -> Moderate intensity")
    elif profile.fitness_level == "intermediate":
        if impact_level == "low" and not (has_knee_injury or has_back_injury or has_shoulder_injury):
            intensity_level = "moderate"
        rationale.append("Intermediate level -> Moderate intensity")
    elif profile.fitness_level == "advanced":
        if impact_level != "low" and profile.age < 50:
            intensity_level = "high"
        rationale.append("Advanced level -> Higher intensity")
    
    # ===== STEP 4: BMI -> IMPACT ADJUSTMENT =====
    if bmi_info.category in ["overweight", "obese"]:
        if impact_level == "high":
            impact_level = "medium"
        if impact_level == "medium":
            impact_level = "low"
        rationale.append(f"BMI category {bmi_info.category} -> Lower impact recommended")
    
    # ===== STEP 5: MORPHOLOGY AS MODULATOR (+/-15-25%) =====
    # Réduire modulation si confiance faible
    modulation_strength = 1.0
    if morphology_result.confidence == "low":
        modulation_strength = 0.5
        rationale.append(f"Morphology confidence is low ({morphology_result.confidence_numeric:.2f}) -> Reduced modulation")
    
    morphology_type = morphology_result.type
    
    # Deltas de modulation (en pourcentage)
    delta_cardio = 0.0
    delta_upper = 0.0
    delta_lower = 0.0
    delta_core = 0.0
    
    if morphology_type == "V":
        # V: epaules larges -> focus lower body
        delta_lower = 20.0 * modulation_strength
        delta_upper = -10.0 * modulation_strength
        delta_cardio = -10.0 * modulation_strength
        rationale.append("V-shape morphology -> +20% lower body, -10% upper body")
    elif morphology_type == "A":
        # A: hanches larges -> focus upper body
        delta_upper = 20.0 * modulation_strength
        delta_lower = -10.0 * modulation_strength
        delta_cardio = -10.0 * modulation_strength
        rationale.append("A-shape morphology -> +20% upper body, -10% lower body")
    elif morphology_type == "O":
        # O: besoin cardio + core
        delta_cardio = 15.0 * modulation_strength
        delta_core = 10.0 * modulation_strength
        delta_upper = -12.5 * modulation_strength
        delta_lower = -12.5 * modulation_strength
        rationale.append("O-shape morphology -> +15% cardio, +10% core")
    elif morphology_type == "H":
        # H: équilibré + légèrement plus core/upper
        delta_core = 10.0 * modulation_strength
        delta_upper = 5.0 * modulation_strength
        delta_lower = -7.5 * modulation_strength
        delta_cardio = -7.5 * modulation_strength
        rationale.append("H-shape morphology -> Balanced with slight core/upper focus")
    # X: pas de changement (déjà équilibré)
    
    # Appliquer deltas
    final_cardio = max(0.0, base_cardio + delta_cardio)
    final_upper = max(0.0, base_upper + delta_upper)
    final_lower = max(0.0, base_lower + delta_lower)
    final_core = max(0.0, base_core + delta_core)
    
    # Normaliser à 100%
    total = final_cardio + final_upper + final_lower + final_core
    if total > 0:
        final_cardio = (final_cardio / total) * 100.0
        final_upper = (final_upper / total) * 100.0
        final_lower = (final_lower / total) * 100.0
        final_core = (final_core / total) * 100.0
    
    focus_dist = FocusDistribution(
        cardio_pct=round(final_cardio, 1),
        upper_body_pct=round(final_upper, 1),
        lower_body_pct=round(final_lower, 1),
        core_pct=round(final_core, 1)
    )
    
    # ===== STEP 6: FREQUENCY & DURATION =====
    # Utiliser disponibilité utilisateur, avec ajustements selon niveau
    recommended_frequency = profile.availability.sessions_per_week
    recommended_duration = profile.availability.minutes_per_session
    
    # Ajuster selon fitness level
    if profile.fitness_level == "beginner" and recommended_frequency > 4:
        recommended_frequency = 4
        rationale.append("Beginner -> Limited to 4 sessions/week max")
    elif profile.fitness_level == "advanced" and recommended_frequency < 3:
        recommended_frequency = 3
        rationale.append("Advanced -> Minimum 3 sessions/week recommended")
    
    # Ajuster durée selon stratégie
    if strategy_type == "fat_loss" and recommended_duration < 30:
        recommended_duration = min(45, recommended_duration + 10)
        rationale.append("Fat loss -> Increased session duration for better results")
    elif strategy_type == "strength" and recommended_duration > 60:
        recommended_duration = 60
        rationale.append("Strength training -> Optimal duration 60min")
    
    logger.info(
        f"Strategy computed: {strategy_type}, intensity={intensity_level}, "
        f"impact={impact_level}, focus={focus_dist.cardio_pct:.1f}% cardio"
    )
    
    return StrategyResult(
        strategy_type=strategy_type,
        intensity_level=intensity_level,
        impact_level=impact_level,
        recommended_frequency=recommended_frequency,
        recommended_session_duration_min=recommended_duration,
        focus_distribution=focus_dist,
        rationale=rationale
    )

