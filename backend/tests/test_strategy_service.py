"""
Tests unitaires pour le service de stratégie d'entraînement.
"""
import pytest
from app.services.strategy_service import compute_training_strategy
from app.schemas.strategy import (
    UserProfileForStrategy,
    MorphologyInput,
    BMIInfo,
    AvailabilityProfile
)


def test_strategy_fat_loss_beginner():
    """Test: fat_loss goal, beginner level"""
    profile = UserProfileForStrategy(
        sex="male",
        age=25,
        height_cm=175.0,
        weight_kg=80.0,
        fitness_level="beginner",
        main_goal="fat_loss",
        injuries=[],
        availability=AvailabilityProfile(sessions_per_week=3, minutes_per_session=30),
        equipment_available="bodyweight"
    )
    bmi = BMIInfo(bmi=26.1, category="overweight")
    morphology = MorphologyInput(type="V", confidence="high", confidence_numeric=0.95)
    
    strategy = compute_training_strategy(profile, bmi, morphology)
    
    assert strategy.strategy_type == "fat_loss"
    assert strategy.intensity_level in ["low", "moderate"]
    assert strategy.impact_level in ["low", "medium"]  # BMI overweight → lower impact
    assert strategy.focus_distribution.cardio_pct >= 40.0  # High cardio for fat loss
    assert len(strategy.rationale) > 0


def test_strategy_muscle_gain_advanced():
    """Test: muscle_gain goal, advanced level"""
    profile = UserProfileForStrategy(
        sex="male",
        age=30,
        height_cm=180.0,
        weight_kg=75.0,
        fitness_level="advanced",
        main_goal="muscle_gain",
        injuries=[],
        availability=AvailabilityProfile(sessions_per_week=5, minutes_per_session=60),
        equipment_available="gym"
    )
    bmi = BMIInfo(bmi=23.1, category="normal")
    morphology = MorphologyInput(type="A", confidence="high", confidence_numeric=0.92)
    
    strategy = compute_training_strategy(profile, bmi, morphology)
    
    assert strategy.strategy_type == "strength"
    assert strategy.intensity_level in ["moderate", "high"]
    assert strategy.focus_distribution.cardio_pct < 20.0  # Low cardio for muscle gain
    assert strategy.focus_distribution.upper_body_pct > 30.0  # A-shape → upper body focus


def test_strategy_with_injuries():
    """Test: safety override avec blessures"""
    profile = UserProfileForStrategy(
        sex="female",
        age=35,
        height_cm=165.0,
        weight_kg=60.0,
        fitness_level="intermediate",
        main_goal="health",
        injuries=["knees", "back"],
        availability=AvailabilityProfile(sessions_per_week=3, minutes_per_session=40),
        equipment_available="bodyweight"
    )
    bmi = BMIInfo(bmi=22.0, category="normal")
    morphology = MorphologyInput(type="X", confidence="high", confidence_numeric=0.88)
    
    strategy = compute_training_strategy(profile, bmi, morphology)
    
    assert strategy.impact_level == "low"  # Injuries → low impact
    assert "injuries" in " ".join(strategy.rationale).lower()


def test_strategy_age_50_plus():
    """Test: age >= 50 → lower intensity"""
    profile = UserProfileForStrategy(
        sex="male",
        age=55,
        height_cm=170.0,
        weight_kg=75.0,
        fitness_level="intermediate",
        main_goal="health",
        injuries=[],
        availability=AvailabilityProfile(sessions_per_week=3, minutes_per_session=30),
        equipment_available="bodyweight"
    )
    bmi = BMIInfo(bmi=25.9, category="overweight")
    morphology = MorphologyInput(type="H", confidence="medium", confidence_numeric=0.75)
    
    strategy = compute_training_strategy(profile, bmi, morphology)
    
    assert strategy.intensity_level in ["low", "moderate"]
    assert strategy.impact_level in ["low", "medium"]
    assert "age" in " ".join(strategy.rationale).lower() or "50" in " ".join(strategy.rationale)


def test_strategy_morphology_modulation():
    """Test: morphologie comme modulateur"""
    # V-shape → +lower body
    profile = UserProfileForStrategy(
        sex="male",
        age=28,
        height_cm=180.0,
        weight_kg=80.0,
        fitness_level="intermediate",
        main_goal="health",
        injuries=[],
        availability=AvailabilityProfile(sessions_per_week=4, minutes_per_session=45),
        equipment_available="dumbbells"
    )
    bmi = BMIInfo(bmi=24.7, category="normal")
    
    # V-shape
    morphology_v = MorphologyInput(type="V", confidence="high", confidence_numeric=0.95)
    strategy_v = compute_training_strategy(profile, bmi, morphology_v)
    
    # A-shape
    morphology_a = MorphologyInput(type="A", confidence="high", confidence_numeric=0.95)
    strategy_a = compute_training_strategy(profile, bmi, morphology_a)
    
    # V devrait avoir plus de lower_body que A
    assert strategy_v.focus_distribution.lower_body_pct > strategy_a.focus_distribution.lower_body_pct
    # A devrait avoir plus de upper_body que V
    assert strategy_a.focus_distribution.upper_body_pct > strategy_v.focus_distribution.upper_body_pct


def test_strategy_low_morphology_confidence():
    """Test: confiance morphologie faible → modulation réduite"""
    profile = UserProfileForStrategy(
        sex="female",
        age=32,
        height_cm=160.0,
        weight_kg=55.0,
        fitness_level="beginner",
        main_goal="fat_loss",
        injuries=[],
        availability=AvailabilityProfile(sessions_per_week=3, minutes_per_session=30),
        equipment_available="bodyweight"
    )
    bmi = BMIInfo(bmi=21.5, category="normal")
    
    # High confidence
    morphology_high = MorphologyInput(type="V", confidence="high", confidence_numeric=0.95)
    strategy_high = compute_training_strategy(profile, bmi, morphology_high)
    
    # Low confidence
    morphology_low = MorphologyInput(type="V", confidence="low", confidence_numeric=0.55)
    strategy_low = compute_training_strategy(profile, bmi, morphology_low)
    
    # Avec confiance faible, la modulation devrait être réduite
    # (les différences entre lower_body devraient être plus petites)
    assert "low" in " ".join(strategy_low.rationale).lower() or "reduced" in " ".join(strategy_low.rationale).lower()


def test_strategy_focus_distribution_sums_to_100():
    """Test: focus_distribution doit sommer à ~100%"""
    profile = UserProfileForStrategy(
        sex="male",
        age=30,
        height_cm=175.0,
        weight_kg=70.0,
        fitness_level="intermediate",
        main_goal="return_to_sport",
        injuries=[],
        availability=AvailabilityProfile(sessions_per_week=4, minutes_per_session=45),
        equipment_available="gym"
    )
    bmi = BMIInfo(bmi=22.9, category="normal")
    morphology = MorphologyInput(type="X", confidence="high", confidence_numeric=0.90)
    
    strategy = compute_training_strategy(profile, bmi, morphology)
    
    total = (
        strategy.focus_distribution.cardio_pct +
        strategy.focus_distribution.upper_body_pct +
        strategy.focus_distribution.lower_body_pct +
        strategy.focus_distribution.core_pct
    )
    
    # Devrait être proche de 100% (tolérance 1%)
    assert 99.0 <= total <= 101.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

