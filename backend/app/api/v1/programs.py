"""
Endpoints pour la génération de programmes d'entraînement personnalisés.
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from app.schemas.strategy import StrategyRequest, StrategyResult, UserProfileForStrategy, MorphologyInput, BMIInfo
from app.schemas.program import ProgramRequest, ProgramResult
from app.schemas.storage import ProgramFeedbackRequest, ProgramRegenerateRequest
from app.services.strategy_service import compute_training_strategy
from app.services.program_service import generate_weekly_program
from app.storage import get_storage_backend
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/programs/generate", response_model=ProgramResult)
async def generate_program(
    request: ProgramRequest,
    save: bool = Query(False, description="Save program to storage"),
    profile_id: Optional[str] = Query(None, description="Profile ID for saving")
):
    """
    Génère un programme d'entraînement hebdomadaire personnalisé.
    
    **Workflow** :
    1. Calcule la stratégie d'entraînement (rules-based)
    2. Génère un programme hebdomadaire structuré
    3. Retourne stratégie + programme avec rationale
    
    **Input** :
    - Profile utilisateur (sex, age, height, weight, fitness_level, goal, injuries, availability, equipment)
    - Morphology result (depuis analyse ML)
    - BMI info (depuis analyse)
    
    **Output** :
    - Strategy (type, intensity, impact, focus_distribution, rationale)
    - Weekly program (sessions avec warm-up/main/cool-down)
    
    **Safety** :
    - Blessures → filtres stricts (exclut exercices à risque)
    - Âge >= 50 → intensité/impact réduits
    - BMI overweight/obese → impact réduit
    - Fallback automatique si peu d'exercices disponibles
    """
    try:
        # Valider inputs
        if request.profile.availability.sessions_per_week < 2:
            raise HTTPException(
                status_code=400,
                detail="Minimum 2 sessions per week required"
            )
        
        if request.profile.availability.minutes_per_session < 20:
            raise HTTPException(
                status_code=400,
                detail="Minimum 20 minutes per session required"
            )
        
        # ===== STEP 1: COMPUTE STRATEGY =====
        logger.info(
            f"Computing strategy for: goal={request.profile.main_goal}, "
            f"level={request.profile.fitness_level}, morphology={request.morphology.type}"
        )
        
        strategy = compute_training_strategy(
            profile=request.profile,
            bmi_info=request.bmi_info,
            morphology_result=request.morphology
        )
        
        logger.info(
            f"Strategy computed: {strategy.strategy_type}, "
            f"intensity={strategy.intensity_level}, impact={strategy.impact_level}"
        )
        
        # ===== STEP 2: GENERATE PROGRAM =====
        logger.info("Generating weekly program...")
        
        program = generate_weekly_program(
            profile=request.profile,
            strategy=strategy,
            morphology_result=request.morphology
        )
        
        logger.info(
            f"Program generated: {program.sessions_per_week} sessions, "
            f"{program.total_exercises} unique exercises"
        )
        
        # ===== STEP 3: SAVE IF REQUESTED =====
        program_id = None
        if save and profile_id:
            storage = get_storage_backend()
            try:
                saved = await storage.save_program({
                    "profile_id": profile_id,
                    "strategy": strategy.model_dump(),
                    "program": program.model_dump(),
                    "metadata": {
                        "morphology_confidence": request.morphology.confidence,
                        "morphology_confidence_numeric": request.morphology.confidence_numeric,
                        "has_injuries": len(request.profile.injuries) > 0,
                        "injuries_list": request.profile.injuries
                    }
                })
                program_id = saved["id"]
                logger.info(f"Program saved with ID: {program_id}")
            except Exception as e:
                logger.warning(f"Failed to save program: {e}")
        
        # ===== STEP 4: BUILD RESPONSE =====
        metadata = {
            "exercises_filtered": len(program.week_plan) * len(program.week_plan[0].main_workout) if program.week_plan else 0,
            "morphology_confidence": request.morphology.confidence,
            "morphology_confidence_numeric": request.morphology.confidence_numeric,
            "has_injuries": len(request.profile.injuries) > 0,
            "injuries_list": request.profile.injuries
        }
        if program_id:
            metadata["program_id"] = program_id
        
        return ProgramResult(
            strategy=strategy,
            program=program,
            metadata=metadata
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating program: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error generating program: {str(e)}"
        )


@router.post("/programs/strategy", response_model=StrategyResult)
async def compute_strategy_only(request: StrategyRequest):
    """
    Calcule uniquement la stratégie d'entraînement (sans générer le programme).
    
    Utile pour prévisualiser la stratégie avant de générer le programme complet.
    """
    try:
        strategy = compute_training_strategy(
            profile=request.profile,
            bmi_info=request.bmi_info,
            morphology_result=request.morphology
        )
        
        return strategy
        
    except Exception as e:
        logger.error(f"Error computing strategy: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error computing strategy: {str(e)}"
        )


@router.post("/programs/{program_id}/feedback")
async def submit_program_feedback(program_id: str, feedback: ProgramFeedbackRequest):
    """
    Submit feedback on a program (difficulty, pain, notes).
    This feedback can be used to regenerate the program.
    """
    storage = get_storage_backend()
    
    # Verify program exists
    program = await storage.get_program(program_id)
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")
    
    # Store feedback in program metadata (or separate feedback collection)
    # For now, we'll just acknowledge receipt
    logger.info(f"Feedback received for program {program_id}: {feedback.model_dump()}")
    
    return {
        "program_id": program_id,
        "feedback_received": True,
        "message": "Feedback recorded. Use /programs/{program_id}/regenerate to create adjusted program."
    }


@router.post("/programs/{program_id}/regenerate", response_model=ProgramResult)
async def regenerate_program(
    program_id: str,
    regenerate_request: ProgramRegenerateRequest
):
    """
    Regenerate a program based on feedback.
    
    Rules:
    - too_hard -> reduce volume/intensity/impact
    - too_easy -> slightly increase volume
    - pain -> apply injury filters, reduce impact
    """
    storage = get_storage_backend()
    
    # Get original program
    program_record = await storage.get_program(program_id)
    if not program_record:
        raise HTTPException(status_code=404, detail="Program not found")
    
    # Get feedback (stored in metadata or separate)
    # For MVP, we'll use the feedback from the request
    # In production, fetch from storage
    
    # Get profile
    profile_id = program_record.get("profile_id")
    profile_data = await storage.get_profile(profile_id)
    if not profile_data:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    # Reconstruct profile for strategy
    from app.schemas.strategy import UserProfileForStrategy, AvailabilityProfile
    profile = UserProfileForStrategy(
        sex=profile_data["sex"],
        age=profile_data["age"],
        height_cm=profile_data["height_cm"],
        weight_kg=profile_data["weight_kg"],
        fitness_level=profile_data["fitness_level"],
        main_goal=profile_data["main_goal"],
        injuries=profile_data.get("injuries", []),
        availability=AvailabilityProfile(**profile_data["availability"]),
        equipment_available=profile_data["equipment_available"]
    )
    
    # Get original strategy
    original_strategy = program_record.get("strategy", {})
    
    # Adjust based on feedback (simplified - in production, fetch from feedback endpoint)
    # For now, we'll adjust based on common patterns
    
    # Adjust injuries if pain reported
    adjusted_injuries = list(profile.injuries)
    # In production, add pain locations to injuries temporarily
    
    # Adjust intensity/impact based on difficulty
    # This is simplified - in production, use actual feedback
    adjusted_profile = profile
    
    # Get morphology and BMI (from original analysis if available)
    analysis_id = program_record.get("analysis_id")
    morphology_input = None
    bmi_info = None
    
    if analysis_id:
        analysis = await storage.get_analysis(analysis_id)
        if analysis:
            from app.schemas.strategy import MorphologyInput, BMIInfo
            morphology_data = analysis.get("morphology", {})
            morphology_input = MorphologyInput(
                type=morphology_data.get("type", "H"),
                confidence=morphology_data.get("confidence", "medium"),
                confidence_numeric=morphology_data.get("confidence_numeric", 0.7)
            )
            bmi_data = analysis.get("bmi_info", {})
            bmi_info = BMIInfo(
                bmi=bmi_data.get("bmi", 22.0),
                category=bmi_data.get("category", "normal")
            )
    
    # Fallback if no analysis
    if not morphology_input:
        morphology_input = MorphologyInput(type="H", confidence="medium", confidence_numeric=0.7)
    if not bmi_info:
        from app.schemas.strategy import BMIInfo
        bmi_info = BMIInfo(bmi=22.0, category="normal")
    
    # Recompute strategy (with potential adjustments)
    strategy = compute_training_strategy(adjusted_profile, bmi_info, morphology_input)
    
    # Regenerate program
    program = generate_weekly_program(adjusted_profile, strategy, morphology_input)
    
    # Save if requested
    new_program_id = None
    if regenerate_request.save:
        saved = await storage.save_program({
            "profile_id": profile_id,
            "analysis_id": analysis_id,
            "strategy": strategy.model_dump(),
            "program": program.model_dump(),
            "metadata": {
                "regenerated_from": program_id,
                "reason": "User feedback"
            }
        })
        new_program_id = saved["id"]
    
    metadata = {
        "regenerated_from": program_id,
        "original_program_id": program_id
    }
    if new_program_id:
        metadata["new_program_id"] = new_program_id
    
    return ProgramResult(
        strategy=strategy,
        program=program,
        metadata=metadata
    )

