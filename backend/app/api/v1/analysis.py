"""
Endpoints pour l'analyse morphologique
"""
from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from typing import Optional, Literal
import logging
from pathlib import Path
from app.services.analysis_service import analyze_image_with_profile
from app.services.pose_validation import validate_photo
from app.schemas.analysis import AnalysisResponse
from app.schemas.validation import PhotoValidationResponse
from app.schemas.user import UserProfile
from app.core.config import settings
from app.core.exceptions import AnalysisError, FileValidationError
from app.utils.file_handler import save_uploaded_image, delete_file

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/analysis/validate-photo", response_model=PhotoValidationResponse)
async def validate_photo_endpoint(
    image: UploadFile = File(...),
    height_cm: Optional[float] = Form(None, description="Taille en cm (optionnel, pour validation guidage)")
):
    """
    Valide une photo avant l'analyse morphologique.
    
    **Input** :
    - **image**: Fichier image (JPEG/PNG, max 10MB)
    - **height_cm**: Taille en cm (optionnel, pour validation guidage)
    
    **Output** :
    - **status**: "ok" | "invalid_photo"
    - **reasons**: Liste des raisons de rejet (ex: "no_person_detected", "missing_head", "missing_legs", "low_confidence", "too_dark", "too_close")
    - **tips**: Conseils clairs pour retirer la photo
    - **debug**: Informations de debug (landmarks_count, visibility_avg, detected_keypoints)
    
    **Raisons possibles** :
    - `no_person_detected` : Aucune personne détectée
    - `missing_head` : Tête non visible
    - `missing_legs` : Jambes non entièrement visibles
    - `low_confidence` : Détection de faible qualité
    - `too_dark` : Photo trop sombre
    - `too_close` : Personne trop proche
    - `too_far` : Personne trop loin
    - `pose_not_centered` : Pose non centrée
    """
    # Validation type fichier (tolérant si content_type manquant)
    if image.content_type and image.content_type not in settings.ALLOWED_IMAGE_TYPES:
        # Vérifier aussi l'extension du fichier comme fallback
        filename_lower = (image.filename or "").lower()
        if not any(filename_lower.endswith(ext) for ext in [".jpg", ".jpeg", ".png"]):
            raise HTTPException(
                status_code=400,
                detail=f"Type de fichier non supporté. Types autorisés: {settings.ALLOWED_IMAGE_TYPES}"
            )
    
    # Lire données image
    try:
        image_data = await image.read()
    except Exception as e:
        logger.error(f"Erreur lecture fichier: {e}")
        raise HTTPException(status_code=400, detail="Erreur lors de la lecture du fichier")
    
    # Validation taille fichier
    size_mb = len(image_data) / (1024 * 1024)
    if size_mb > settings.MAX_UPLOAD_SIZE_MB:
        raise HTTPException(
            status_code=400,
            detail=f"Fichier trop volumineux. Taille max: {settings.MAX_UPLOAD_SIZE_MB}MB"
        )
    
    temp_path = None
    try:
        # Sauvegarder image temporaire
        temp_path = await save_uploaded_image(image_data, image.filename)
        
        # Valider la photo
        validation_result = validate_photo(temp_path)
        
        logger.info(f"Validation photo - status: {validation_result['status']}, reasons: {validation_result['reasons']}")
        
        return PhotoValidationResponse(**validation_result)
    
    except FileValidationError as e:
        logger.warning(f"Erreur validation fichier: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    
    except Exception as e:
        logger.error(f"Erreur lors de la validation: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Erreur interne lors de la validation: {str(e)}"
        )
    
    finally:
        # Nettoyer fichier temporaire
        if temp_path and temp_path.exists():
            delete_file(temp_path)


@router.post("/analysis/analyze", response_model=AnalysisResponse)
async def analyze_photo(
    image: UploadFile = File(...),
    height_cm: float = Form(..., description="Taille en cm (requis)"),
    weight_kg: float = Form(..., description="Poids en kg (requis)"),
    age: Optional[int] = Form(None, description="Âge en années"),
    gender: Optional[Literal["male", "female"]] = Form(None, description="Genre"),
    goal: Optional[Literal["weight_loss", "muscle_gain", "maintenance", "endurance"]] = Form(
        None, 
        description="Objectif fitness"
    ),
    enable_guidance: bool = Form(True, description="Activer validation pose"),
    save: bool = Form(False, description="Save analysis to storage"),
    profile_id: Optional[str] = Form(None, description="Profile ID for saving")
):
    """
    Analyse une photo pour déterminer la morphologie corporelle.
    
    **Input** :
    - **image**: Fichier image (JPEG/PNG, max 10MB)
    - **height_cm**: Taille réelle en cm (requis)
    - **weight_kg**: Poids en kg (requis)
    - **age**: Âge en années (optionnel)
    - **gender**: Genre (optionnel)
    - **goal**: Objectif fitness (optionnel)
    - **enable_guidance**: Activer validation pose (défaut: True)
    
    **Output** :
    - Mesures corporelles (shoulder_width, hips, waist, arm_length, leg_length)
    - Morphologie (type V/A/H/X/O, ratios, confidence)
    - Composition corporelle (BMI, category, status)
    - Insights et recommandations
    """
    # Validation type fichier (tolérant si content_type manquant)
    if image.content_type and image.content_type not in settings.ALLOWED_IMAGE_TYPES:
        # Vérifier aussi l'extension du fichier comme fallback
        filename_lower = (image.filename or "").lower()
        if not any(filename_lower.endswith(ext) for ext in [".jpg", ".jpeg", ".png"]):
            raise HTTPException(
                status_code=400,
                detail=f"Type de fichier non supporté. Types autorisés: {settings.ALLOWED_IMAGE_TYPES}"
            )
    
    # Lire données image
    try:
        image_data = await image.read()
    except Exception as e:
        logger.error(f"Erreur lecture fichier: {e}")
        raise HTTPException(status_code=400, detail="Erreur lors de la lecture du fichier")
    
    # Validation taille fichier
    size_mb = len(image_data) / (1024 * 1024)
    if size_mb > settings.MAX_UPLOAD_SIZE_MB:
        raise HTTPException(
            status_code=400,
            detail=f"Fichier trop volumineux. Taille max: {settings.MAX_UPLOAD_SIZE_MB}MB"
        )
    
    # Validation user profile
    try:
        user_profile = UserProfile(
            height_cm=height_cm,
            weight_kg=weight_kg,
            age=age,
            gender=gender,
            goal=goal
        )
    except Exception as e:
        raise HTTPException(
            status_code=422,
            detail=f"Données utilisateur invalides: {str(e)}"
        )
    
    temp_path = None
    try:
        logger.info(f"Début analyse - height: {height_cm}cm, weight: {weight_kg}kg, goal: {goal}")
        
        # Étape 1 : Validation de la photo
        temp_path = await save_uploaded_image(image_data, image.filename)
        validation_result = validate_photo(temp_path)
        
        if validation_result["status"] == "invalid_photo":
            logger.warning(f"Photo invalide - reasons: {validation_result['reasons']}")
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "Photo invalide pour l'analyse",
                    "reasons": validation_result["reasons"],
                    "tips": validation_result["tips"]
                }
            )
        
        logger.info("Photo validée, procédure à l'analyse...")
        
        # Étape 2 : Analyser l'image avec profil utilisateur
        result = await analyze_image_with_profile(
            image_data=image_data,
            user_profile=user_profile,
            enable_guidance=enable_guidance
        )
        
        logger.info(f"Résultat analyse reçu - clés: {list(result.keys())}")
        
        # Save if requested
        analysis_id = None
        if save and profile_id:
            from app.storage import get_storage_backend
            storage = get_storage_backend()
            try:
                saved = await storage.save_analysis({
                    "profile_id": profile_id,
                    "photo_validation_status": validation_result.get("status"),
                    "measurements_cm": result["measurements_cm"],
                    "ratios": result["morphology"]["ratios"],
                    "morphology": {
                        "type": result["morphology"]["type"],
                        "confidence": result["morphology"]["confidence"],
                        "confidence_numeric": result["morphology"]["confidence_numeric"],
                        "probabilities": result["morphology"]["probabilities"]
                    },
                    "bmi_info": {
                        "bmi": result["body_composition"]["bmi"],
                        "category": result["body_composition"]["category"]
                    },
                    "raw_response": result
                })
                analysis_id = saved["id"]
                logger.info(f"Analysis saved with ID: {analysis_id}")
            except Exception as e:
                logger.warning(f"Failed to save analysis: {e}")
        
        # Validation et conversion en schéma Pydantic
        try:
            response = AnalysisResponse(**result)
            logger.info("Schéma Pydantic validé avec succès")
            return response
        except Exception as e:
            logger.error(f"Erreur validation schéma Pydantic: {e}", exc_info=True)
            logger.error(f"Données reçues: {result}")
            raise HTTPException(
                status_code=500,
                detail=f"Erreur de formatage de la réponse: {str(e)}"
            )
    
    except FileValidationError as e:
        logger.warning(f"Erreur validation fichier: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    
    except AnalysisError as e:
        logger.warning(f"Erreur analyse: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    
    except HTTPException:
        raise  # Re-lancer les HTTPException (comme validation invalide)
    
    except Exception as e:
        logger.error(f"Erreur inattendue lors de l'analyse: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Erreur interne lors de l'analyse de l'image"
        )
    
    finally:
        # Nettoyer fichier temporaire
        if temp_path and temp_path.exists():
            delete_file(temp_path)

