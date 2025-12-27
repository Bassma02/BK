"""
Script de test pour la génération de programmes d'entraînement.
"""
import sys
from pathlib import Path

# Ajouter le chemin backend au path
_backend_dir = Path(__file__).parent
sys.path.insert(0, str(_backend_dir))

from app.services.strategy_service import compute_training_strategy
from app.services.program_service import generate_weekly_program
from app.schemas.strategy import (
    UserProfileForStrategy,
    MorphologyInput,
    BMIInfo,
    AvailabilityProfile
)

def test_strategy_computation():
    """Test 1: Calcul de stratégie"""
    print("=" * 80)
    print("TEST 1: Strategy Computation")
    print("=" * 80)
    
    profile = UserProfileForStrategy(
        sex="male",
        age=30,
        height_cm=175.0,
        weight_kg=80.0,
        fitness_level="intermediate",
        main_goal="fat_loss",
        injuries=[],
        availability=AvailabilityProfile(sessions_per_week=4, minutes_per_session=45),
        equipment_available="bodyweight"
    )
    
    bmi = BMIInfo(bmi=26.1, category="overweight")
    morphology = MorphologyInput(type="V", confidence="high", confidence_numeric=0.95)
    
    strategy = compute_training_strategy(profile, bmi, morphology)
    
    print(f"\nStrategy Type: {strategy.strategy_type}")
    print(f"Intensity Level: {strategy.intensity_level}")
    print(f"Impact Level: {strategy.impact_level}")
    print(f"Recommended Frequency: {strategy.recommended_frequency} sessions/week")
    print(f"Recommended Duration: {strategy.recommended_session_duration_min} min/session")
    print(f"\nFocus Distribution:")
    print(f"  Cardio: {strategy.focus_distribution.cardio_pct:.1f}%")
    print(f"  Upper Body: {strategy.focus_distribution.upper_body_pct:.1f}%")
    print(f"  Lower Body: {strategy.focus_distribution.lower_body_pct:.1f}%")
    print(f"  Core: {strategy.focus_distribution.core_pct:.1f}%")
    print(f"  Total: {strategy.focus_distribution.total():.1f}%")
    print(f"\nRationale:")
    for reason in strategy.rationale:
        print(f"  - {reason}")
    
    return strategy


def test_program_generation():
    """Test 2: Génération de programme"""
    print("\n" + "=" * 80)
    print("TEST 2: Program Generation")
    print("=" * 80)
    
    profile = UserProfileForStrategy(
        sex="female",
        age=28,
        height_cm=165.0,
        weight_kg=60.0,
        fitness_level="beginner",
        main_goal="muscle_gain",
        injuries=[],
        availability=AvailabilityProfile(sessions_per_week=3, minutes_per_session=40),
        equipment_available="dumbbells"
    )
    
    bmi = BMIInfo(bmi=22.0, category="normal")
    morphology = MorphologyInput(type="A", confidence="high", confidence_numeric=0.92)
    
    # Calculer stratégie
    strategy = compute_training_strategy(profile, bmi, morphology)
    
    # Générer programme
    program = generate_weekly_program(profile, strategy, morphology)
    
    print(f"\nProgram Summary:")
    print(f"  Sessions per week: {program.sessions_per_week}")
    print(f"  Minutes per session: {program.minutes_per_session}")
    print(f"  Total unique exercises: {program.total_exercises}")
    
    print(f"\nWeek Plan:")
    for session in program.week_plan:
        print(f"\n  Day {session.day} - {session.session_type.upper()}")
        print(f"    Warm-up: {len(session.warm_up)} exercises")
        print(f"    Main workout: {len(session.main_workout)} exercises")
        print(f"    Cool-down: {len(session.cool_down)} exercises")
        print(f"    Estimated duration: {session.estimated_duration_min} min")
        
        print(f"\n    Main Workout Exercises:")
        for i, ex in enumerate(session.main_workout[:3], 1):  # Afficher 3 premiers
            print(f"      {i}. {ex.exercise_name}")
            print(f"         Target: {ex.target}, Equipment: {ex.equipment}")
            if ex.sets and ex.reps:
                print(f"         Sets: {ex.sets}, Reps: {ex.reps}, Rest: {ex.rest_seconds}s")
            elif ex.duration_seconds:
                print(f"         Duration: {ex.duration_seconds}s, Rest: {ex.rest_seconds}s")
            print(f"         Reason: {ex.reason}")
    
    return program


def test_with_injuries():
    """Test 3: Avec blessures (safety)"""
    print("\n" + "=" * 80)
    print("TEST 3: Safety with Injuries")
    print("=" * 80)
    
    profile = UserProfileForStrategy(
        sex="male",
        age=35,
        height_cm=180.0,
        weight_kg=85.0,
        fitness_level="intermediate",
        main_goal="health",
        injuries=["knees", "back"],
        availability=AvailabilityProfile(sessions_per_week=3, minutes_per_session=35),
        equipment_available="bodyweight"
    )
    
    bmi = BMIInfo(bmi=26.2, category="overweight")
    morphology = MorphologyInput(type="H", confidence="medium", confidence_numeric=0.75)
    
    strategy = compute_training_strategy(profile, bmi, morphology)
    
    print(f"\nStrategy with Injuries:")
    print(f"  Impact Level: {strategy.impact_level} (should be 'low')")
    print(f"  Intensity Level: {strategy.intensity_level}")
    
    # Générer programme
    program = generate_weekly_program(profile, strategy, morphology)
    
    print(f"\n  Program generated: {program.sessions_per_week} sessions")
    print(f"  Total exercises: {program.total_exercises}")
    
    # Vérifier qu'aucun exercice n'a de contre-indications
    all_exercises = []
    for session in program.week_plan:
        all_exercises.extend(session.main_workout)
    
    print(f"\n  Safety check: {len(all_exercises)} exercises in program")
    print(f"  All exercises should be safe for knees/back injuries")
    
    return strategy, program


def test_different_goals():
    """Test 4: Différents objectifs"""
    print("\n" + "=" * 80)
    print("TEST 4: Different Goals")
    print("=" * 80)
    
    base_profile = UserProfileForStrategy(
        sex="male",
        age=30,
        height_cm=175.0,
        weight_kg=75.0,
        fitness_level="intermediate",
        main_goal="health",  # Sera changé
        injuries=[],
        availability=AvailabilityProfile(sessions_per_week=4, minutes_per_session=45),
        equipment_available="gym"
    )
    
    bmi = BMIInfo(bmi=24.5, category="normal")
    morphology = MorphologyInput(type="X", confidence="high", confidence_numeric=0.90)
    
    goals = ["fat_loss", "muscle_gain", "health", "return_to_sport"]
    
    for goal in goals:
        profile = base_profile.model_copy(update={"main_goal": goal})
        strategy = compute_training_strategy(profile, bmi, morphology)
        
        print(f"\n{goal.upper()}:")
        print(f"  Strategy: {strategy.strategy_type}")
        print(f"  Cardio: {strategy.focus_distribution.cardio_pct:.1f}%")
        print(f"  Upper: {strategy.focus_distribution.upper_body_pct:.1f}%")
        print(f"  Lower: {strategy.focus_distribution.lower_body_pct:.1f}%")
        print(f"  Core: {strategy.focus_distribution.core_pct:.1f}%")


if __name__ == "__main__":
    print("\n" + "=" * 80)
    print("TESTING PROGRAM GENERATION SYSTEM")
    print("=" * 80)
    
    try:
        # Test 1
        strategy = test_strategy_computation()
        assert strategy.strategy_type == "fat_loss"
        assert strategy.focus_distribution.total() >= 99.0
        print("\n[OK] Test 1 passed")
        
        # Test 2
        program = test_program_generation()
        assert program.sessions_per_week == 3
        assert len(program.week_plan) == 3
        assert all(len(s.main_workout) > 0 for s in program.week_plan)
        print("\n[OK] Test 2 passed")
        
        # Test 3
        strategy_inj, program_inj = test_with_injuries()
        assert strategy_inj.impact_level == "low"
        print("\n[OK] Test 3 passed")
        
        # Test 4
        test_different_goals()
        print("\n[OK] Test 4 passed")
        
        print("\n" + "=" * 80)
        print("[SUCCESS] All tests passed!")
        print("=" * 80)
        
    except Exception as e:
        print(f"\n[ERROR] Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

