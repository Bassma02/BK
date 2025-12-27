"""
Service d'analyse morphologique - Intégration BodyFit AI
"""
import sys
import math
import time
from pathlib import Path
from typing import Optional, Dict, Any
import cv2
import numpy as np
from app.core.config import settings
from app.core.exceptions import AnalysisError, FileValidationError
from app.utils.file_handler import save_uploaded_image, delete_file
from app.utils.mediapipe_loader import get_mediapipe_pose, get_pose_landmark
from app.schemas.user import UserProfile
from app.ml.morphology_loader import get_morphology_predictor
from app.ml.ratio_utils import compute_ratios, compute_confidence_qualitative
import logging

logger = logging.getLogger(__name__)

# Ajouter le chemin bodyfit_ai au path Python
BODYFIT_AI_PATH = Path(settings.BODYFIT_AI_PATH).resolve()
if not BODYFIT_AI_PATH.exists():
    raise AnalysisError(f"Chemin BodyFit AI introuvable: {BODYFIT_AI_PATH}")

if str(BODYFIT_AI_PATH) not in sys.path:
    sys.path.insert(0, str(BODYFIT_AI_PATH))

# Imports depuis bodyfit_ai (lazy loading pour éviter erreurs au démarrage)
def _import_bodyfit_modules():
    """Importe les modules BodyFit AI de manière lazy"""
    try:
        # Import guidance (depuis bodyfit_ai/)
        from guidance import validate_pose_in_circle
        return validate_pose_in_circle
    except ImportError as e:
        logger.error(f"Erreur import bodyfit_ai: {e}")
        raise AnalysisError(f"Module BodyFit AI non trouvé. Vérifiez le chemin: {BODYFIT_AI_PATH}")

# Import MediaPipe sera fait dans les fonctions où nécessaire


def distance_px(p1, p2, w, h):
    """Distance euclidienne en pixels"""
    x1, y1 = p1.x * w, p1.y * h
    x2, y2 = p2.x * w, p2.y * h
    return math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2)


def midpoint(p1, p2):
    """Milieu 2D entre deux landmarks"""
    class P:
        pass
    m = P()
    m.x = (p1.x + p2.x) / 2
    m.y = (p1.y + p2.y) / 2
    m.z = 0
    return m


async def analyze_image(
    image_data: bytes,
    height_cm: Optional[float] = None,
    enable_guidance: bool = True
) -> Dict[str, Any]:
    """
    Analyse une image et retourne la morphologie corporelle.
    
    Args:
        image_data: Bytes de l'image
        height_cm: Taille réelle en cm (optionnel, mais recommandé)
        enable_guidance: Activer validation pose
    
    Returns:
        Dict avec measurements, morphology, ratios, confidence
    
    Raises:
        AnalysisError: Si l'analyse échoue
        FileValidationError: Si l'image est invalide
    """
    temp_path = None
    
    try:
        # Sauvegarder image temporaire
        temp_path = await save_uploaded_image(image_data)
        
        # Charger image avec OpenCV
        img = cv2.imread(str(temp_path))
        if img is None:
            raise AnalysisError("Impossible de charger l'image. Format non supporté.")
        
        h, w, _ = img.shape
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        # Détection pose avec MediaPipe (singleton pour performance)
        pose = get_mediapipe_pose()
        results = pose.process(img_rgb)
        
        if not results.pose_landmarks:
            raise AnalysisError("Aucun corps détecté dans l'image. Assurez-vous que la personne est visible et bien éclairée.")
        
        lm = results.pose_landmarks.landmark
        
        # Obtenir POSE_LM via la fonction utilitaire
        POSE_LM = get_pose_landmark()
        
        # Validation guidage si activé
        if enable_guidance:
            validate_pose_in_circle = _import_bodyfit_modules()
            keypoints = {
                "nose": lm[POSE_LM.NOSE.value],
                "left_ankle": lm[POSE_LM.LEFT_ANKLE.value],
                "right_ankle": lm[POSE_LM.RIGHT_ANKLE.value],
                "left_shoulder": lm[POSE_LM.LEFT_SHOULDER.value],
                "right_shoulder": lm[POSE_LM.RIGHT_SHOULDER.value],
                "left_hip": lm[POSE_LM.LEFT_HIP.value],
                "right_hip": lm[POSE_LM.RIGHT_HIP.value],
            }
            
            ok, details = validate_pose_in_circle(keypoints, w, h)
            if not ok:
                raise AnalysisError(
                    f"Photo refusée (guidage non respecté). "
                    f"Détails: {details}"
                )
        
        # Calcul des mesures (code extrait de extract_measurements.py)
        measurements_cm = _calculate_measurements(lm, POSE_LM, w, h, height_cm)
        
        if measurements_cm is None:
            raise AnalysisError("Impossible de calculer les mesures corporelles.")
        
        # Timing: Start morphology prediction
        start_time = time.time()
        
        # Préparer les mesures pour le modèle ML
        # Le modèle attend: ShoulderWidth, Waist, Hips, LegLength, TotalHeight
        # TotalHeight peut être calculé depuis height_cm ou estimé
        ml_measurements = {
            "ShoulderWidth": measurements_cm["ShoulderWidth"],
            "Waist": measurements_cm["Waist"],
            "Hips": measurements_cm["Hips"],
            "LegLength": measurements_cm["LegLength"],
            "TotalHeight": height_cm if height_cm else measurements_cm["LegLength"] * 1.9  # Estimation si non fourni
        }
        
        # Ajouter Age et Gender si disponibles (optionnels)
        # Note: Ces valeurs ne sont pas disponibles dans analyze_image, mais peuvent être ajoutées plus tard
        
        # Compute ratios with validation
        ratios_start = time.time()
        ratios_dict, ratio_error = compute_ratios(ml_measurements)
        ratios_time_ms = (time.time() - ratios_start) * 1000
        
        if ratio_error:
            logger.warning(f"Ratio validation failed: {ratio_error}, returning unknown morphology")
            # Return unknown morphology with low confidence
            result = {
                "measurements_cm": {
                    "ShoulderWidth": round(measurements_cm["ShoulderWidth"], 2),
                    "Hips": round(measurements_cm["Hips"], 2),
                    "Waist": round(measurements_cm["Waist"], 2),
                    "ArmLength": round(measurements_cm["ArmLength"], 2),
                    "LegLength": round(measurements_cm["LegLength"], 2),
                },
                "scale_cm_per_px": round(measurements_cm.get("scale_cm_per_px", 0), 5),
                "morphology": "unknown",
                "ratios": {},
                "confidence": "low",
                "confidence_numeric": 0.0,
                "probabilities": {}
            }
            logger.warning(f"Morphology prediction skipped due to invalid ratios: {ratio_error}")
            return result
        
        # Get cached predictor (singleton)
        predictor = get_morphology_predictor()
        
        # Prédiction ML
        predict_start = time.time()
        morphology_result = predictor.predict(ml_measurements)
        predict_time_ms = (time.time() - predict_start) * 1000
        
        # Convertir confidence numérique en qualitatif avec margin logic
        confidence_numeric = morphology_result["confidence_numeric"]
        confidence_qualitative = compute_confidence_qualitative(
            confidence_numeric,
            morphology_result["probabilities"]
        )
        
        # Use ratios from validation (already computed)
        ratios = {
            "shoulder_hip_ratio": ratios_dict.get("shoulder_to_hip_ratio", 0.0),
            "waist_hip_ratio": ratios_dict.get("waist_to_hip_ratio", 0.0),
            "leg_height_ratio": ratios_dict.get("leg_to_height_ratio", 0.0)
        }
        
        # Formatage résultat
        total_time_ms = (time.time() - start_time) * 1000
        result = {
            "measurements_cm": {
                "ShoulderWidth": round(measurements_cm["ShoulderWidth"], 2),
                "Hips": round(measurements_cm["Hips"], 2),
                "Waist": round(measurements_cm["Waist"], 2),
                "ArmLength": round(measurements_cm["ArmLength"], 2),
                "LegLength": round(measurements_cm["LegLength"], 2),
            },
            "scale_cm_per_px": round(measurements_cm.get("scale_cm_per_px", 0), 5),
            "morphology": morphology_result["morphology"],
            "ratios": ratios,
            "confidence": confidence_qualitative,
            "confidence_numeric": round(confidence_numeric, 3),
            "probabilities": morphology_result["probabilities"]
        }
        
        logger.info(
            f"Analyse ML réussie: morphology={result['morphology']}, "
            f"confidence={confidence_numeric:.2%} ({confidence_qualitative}), "
            f"timing: ratios={ratios_time_ms:.1f}ms, predict={predict_time_ms:.1f}ms, total={total_time_ms:.1f}ms"
        )
        return result
    
    except AnalysisError:
        raise  # Re-lancer les erreurs d'analyse
    except Exception as e:
        logger.error(f"Erreur lors de l'analyse: {str(e)}", exc_info=True)
        raise AnalysisError(f"Erreur lors de l'analyse de l'image: {str(e)}")
    
    finally:
        # Nettoyer fichier temporaire
        if temp_path and temp_path.exists():
            delete_file(temp_path)


def _calculate_measurements(lm, POSE_LM, w, h, height_cm: Optional[float]) -> Optional[Dict[str, float]]:
    """
    Calcule les mesures corporelles depuis les landmarks MediaPipe.
    
    Args:
        lm: Liste des landmarks MediaPipe
        POSE_LM: Enum PoseLandmark
        w: Largeur image
        h: Hauteur image
        height_cm: Taille réelle en cm (optionnel)
    
    Returns:
        Dict avec mesures en cm, ou None si erreur
    """
    # Points clés
    ls = lm[POSE_LM.LEFT_SHOULDER.value]
    rs = lm[POSE_LM.RIGHT_SHOULDER.value]
    lh = lm[POSE_LM.LEFT_HIP.value]
    rh = lm[POSE_LM.RIGHT_HIP.value]
    le = lm[POSE_LM.LEFT_ELBOW.value]
    re = lm[POSE_LM.RIGHT_ELBOW.value]
    lw = lm[POSE_LM.LEFT_WRIST.value]
    rw = lm[POSE_LM.RIGHT_WRIST.value]
    lk = lm[POSE_LM.LEFT_KNEE.value]
    rk = lm[POSE_LM.RIGHT_KNEE.value]
    la = lm[POSE_LM.LEFT_ANKLE.value]
    ra = lm[POSE_LM.RIGHT_ANKLE.value]
    nose = lm[POSE_LM.NOSE.value]
    
    mid_ankles = midpoint(la, ra)
    
    # Hauteur corps en pixels (nez → chevilles)
    body_height_px = distance_px(nose, mid_ankles, w, h)
    if body_height_px <= 1:
        logger.warning("body_height_px invalide (trop petit)")
        return None
    
    # Mesures en pixels
    measurements_px = {
        "body_height_px": body_height_px,
        "shoulder_width_px": distance_px(ls, rs, w, h),
        "hip_width_px": distance_px(lh, rh, w, h),
        "arm_length_px": (
            (distance_px(ls, le, w, h) + distance_px(le, lw, w, h)) +
            (distance_px(rs, re, w, h) + distance_px(re, rw, w, h))
        ) / 2,
        "leg_length_px": (
            (distance_px(lh, lk, w, h) + distance_px(lk, la, w, h)) +
            (distance_px(rh, rk, w, h) + distance_px(rk, ra, w, h))
        ) / 2
    }
    
    # Conversion pixels → cm
    if height_cm is None or height_cm <= 0:
        # Si pas de taille fournie, on ne peut pas convertir
        logger.warning("height_cm non fourni, impossible de convertir en cm")
        return None
    
    scale = height_cm / measurements_px["body_height_px"]
    
    measurements_cm = {
        "ShoulderWidth": measurements_px["shoulder_width_px"] * scale,
        "Hips": measurements_px["hip_width_px"] * scale,
        "ArmLength": measurements_px["arm_length_px"] * scale,
        "LegLength": measurements_px["leg_length_px"] * scale,
        "Waist": (measurements_px["shoulder_width_px"] + measurements_px["hip_width_px"]) / 2 * 0.9 * scale,
        "scale_cm_per_px": scale
    }
    
    return measurements_cm


def calculate_bmi(weight_kg: float, height_cm: float) -> float:
    """
    Calcule l'Indice de Masse Corporelle (BMI).
    
    Args:
        weight_kg: Poids en kg
        height_cm: Taille en cm
    
    Returns:
        BMI (float)
    """
    height_m = height_cm / 100.0
    bmi = weight_kg / (height_m ** 2)
    return round(bmi, 1)


def classify_bmi_category(bmi: float) -> tuple[str, str]:
    """
    Classe le BMI en catégorie.
    
    Args:
        bmi: Indice de masse corporelle
    
    Returns:
        Tuple (category, status) où:
        - category: "underweight" | "normal" | "overweight" | "obese"
        - status: Description textuelle
    """
    if bmi < 18.5:
        return "underweight", "Underweight"
    elif bmi < 25:
        return "normal", "Normal weight"
    elif bmi < 30:
        return "overweight", "Overweight"
    else:
        return "obese", "Obese"


def generate_insights(
    morphology_type: str,
    bmi_category: str,
    goal: Optional[str] = None
) -> dict:
    """
    Génère des insights et recommandations basiques.
    
    Args:
        morphology_type: Type de morphologie (V, A, H, X, O)
        bmi_category: Catégorie BMI
        goal: Objectif utilisateur (optionnel)
    
    Returns:
        Dict avec summary et recommendations
    """
    morphology_names = {
        "V": "V-shaped (inverted triangle)",
        "A": "A-shaped (pear)",
        "H": "H-shaped (rectangle)",
        "X": "X-shaped (hourglass)",
        "O": "O-shaped (apple)"
    }
    
    morphology_name = morphology_names.get(morphology_type, morphology_type)
    
    # Summary
    summary = f"Your body type is {morphology_name} with {bmi_category} BMI."
    
    # Recommendations basiques
    recommendations = []
    
    # Recommandations basées sur BMI
    if bmi_category == "underweight":
        recommendations.append("Consider a balanced diet with adequate calories")
        recommendations.append("Focus on strength training to build muscle mass")
    elif bmi_category == "overweight" or bmi_category == "obese":
        recommendations.append("Focus on cardiovascular exercises for weight loss")
        recommendations.append("Consider a calorie-controlled diet")
    else:
        recommendations.append("Maintain your current healthy lifestyle")
    
    # Recommandations basées sur morphologie
    if morphology_type == "V":
        recommendations.append("Focus on lower body exercises to balance proportions")
    elif morphology_type == "A":
        recommendations.append("Focus on upper body strength training")
    elif morphology_type == "H":
        recommendations.append("Focus on creating curves with targeted exercises")
    elif morphology_type == "X":
        recommendations.append("Maintain your balanced proportions")
    elif morphology_type == "O":
        recommendations.append("Focus on core strength and overall body toning")
    
    # Recommandations basées sur goal
    if goal == "weight_loss":
        recommendations.append("Combine cardio and strength training for optimal results")
    elif goal == "muscle_gain":
        recommendations.append("Prioritize progressive overload in strength training")
    elif goal == "endurance":
        recommendations.append("Focus on cardiovascular and functional training")
    
    return {
        "summary": summary,
        "recommendations": recommendations[:3]  # Limiter à 3 recommandations
    }


async def analyze_image_with_profile(
    image_data: bytes,
    user_profile: UserProfile,
    enable_guidance: bool = True
) -> Dict[str, Any]:
    """
    Analyse une image avec profil utilisateur complet.
    
    Args:
        image_data: Bytes de l'image
        user_profile: Profil utilisateur (height, weight, age, gender, goal)
        enable_guidance: Activer validation pose
    
    Returns:
        Dict avec measurements, morphology, body_composition, insights
    """
    # Appeler la fonction d'analyse existante
    # Note: analyze_image utilise déjà le modèle ML, mais sans Age/Gender
    # On pourrait améliorer en passant Age/Gender directement, mais pour l'instant
    # on garde la compatibilité avec l'API existante
    base_result = await analyze_image(
        image_data=image_data,
        height_cm=user_profile.height_cm,
        enable_guidance=enable_guidance
    )
    
    # Optionnel: Ré-exécuter la prédiction ML avec Age et Gender si disponibles
    # pour améliorer la précision (à implémenter si nécessaire)
    
    # Calculer BMI
    bmi = calculate_bmi(user_profile.weight_kg, user_profile.height_cm)
    bmi_category, bmi_status = classify_bmi_category(bmi)
    
    # Générer insights
    insights = generate_insights(
        morphology_type=base_result["morphology"],
        bmi_category=bmi_category,
        goal=user_profile.goal
    )
    
    # Formater résultat selon nouveau schéma
    result = {
        "measurements_cm": {
            "shoulder_width": base_result["measurements_cm"]["ShoulderWidth"],
            "hips": base_result["measurements_cm"]["Hips"],
            "waist": base_result["measurements_cm"]["Waist"],
            "arm_length": base_result["measurements_cm"]["ArmLength"],
            "leg_length": base_result["measurements_cm"]["LegLength"],
        },
        "scale_cm_per_px": base_result["scale_cm_per_px"],
        "morphology": {
            "type": base_result["morphology"],
            "confidence": base_result["confidence"],
            "confidence_numeric": base_result.get("confidence_numeric", 0.0),
            "ratios": base_result["ratios"],
            "probabilities": base_result.get("probabilities", {})
        },
        "body_composition": {
            "bmi": bmi,
            "category": bmi_category,
            "bmi_status": bmi_status
        },
        "insights": insights
    }
    
    logger.info(f"Analyse complète réussie: morphology={base_result['morphology']}, BMI={bmi} ({bmi_category})")
    return result

