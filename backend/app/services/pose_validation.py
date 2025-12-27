"""
Service de validation de pose avec MediaPipe
"""
import cv2
import numpy as np
from typing import Dict, List, Tuple, Optional
from pathlib import Path
import logging

from app.utils.mediapipe_loader import get_mediapipe_pose, get_pose_landmark
from app.core.exceptions import AnalysisError
import sys
from app.core.config import settings

logger = logging.getLogger(__name__)

# Ajouter le chemin bodyfit_ai au path Python
BODYFIT_AI_PATH = Path(settings.BODYFIT_AI_PATH).resolve()
if str(BODYFIT_AI_PATH) not in sys.path:
    sys.path.insert(0, str(BODYFIT_AI_PATH))

# Import guidance si disponible
def _import_guidance():
    """Importe le module guidance de manière lazy"""
    try:
        from guidance import validate_pose_in_circle
        return validate_pose_in_circle
    except ImportError:
        return None


def validate_photo(
    image_path: Path,
    min_visibility_threshold: float = 0.5,
    min_brightness_threshold: float = 30.0
) -> Dict:
    """
    Valide une photo pour l'analyse morphologique.
    
    Args:
        image_path: Chemin vers l'image
        min_visibility_threshold: Seuil minimum de visibilité des landmarks (0-1)
        min_brightness_threshold: Seuil minimum de luminosité (0-255)
    
    Returns:
        Dict avec:
        - status: "ok" | "invalid_photo"
        - reasons: Liste des raisons de rejet
        - tips: Liste des conseils
        - debug: Informations de debug
    """
    reasons = []
    tips = []
    debug_info = {}
    
    # Charger l'image
    img = cv2.imread(str(image_path))
    if img is None:
        return {
            "status": "invalid_photo",
            "reasons": ["image_load_failed"],
            "tips": ["Vérifiez que le fichier est une image valide (JPEG/PNG)"],
            "debug": {}
        }
    
    h, w, _ = img.shape
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    
    # Convertir en niveaux de gris pour analyse de luminosité
    img_gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # Vérifier la luminosité
    mean_brightness = np.mean(img_gray)
    debug_info["brightness"] = float(mean_brightness)
    
    if mean_brightness < min_brightness_threshold:
        reasons.append("too_dark")
        tips.append("La photo est trop sombre. Assurez-vous d'avoir un bon éclairage.")
    
    # Détection pose avec MediaPipe
    # Appeler get_mediapipe_pose() en premier pour initialiser MediaPipe correctement
    pose = get_mediapipe_pose()
    results = pose.process(img_rgb)
    
    # Vérifier si une personne est détectée
    if not results.pose_landmarks:
        return {
            "status": "invalid_photo",
            "reasons": ["no_person_detected"],
            "tips": [
                "Aucune personne détectée dans l'image.",
                "Assurez-vous que la personne est entièrement visible.",
                "Vérifiez l'éclairage de la photo."
            ],
            "debug": {
                "landmarks_count": 0,
                "brightness": float(mean_brightness)
            }
        }
    
    lm = results.pose_landmarks.landmark
    
    # Obtenir POSE_LM - utiliser la même approche que analysis_service.py qui fonctionne
    # NOTE: Nécessite Python 3.11 (ou 3.10) - Python 3.12 non supporté
    POSE_LM = get_pose_landmark()
    
    # Compter les landmarks détectés
    landmarks_count = len([l for l in lm if l.visibility > 0.1])
    debug_info["landmarks_count"] = landmarks_count
    
    # Points clés à vérifier
    key_points = {
        "nose": (POSE_LM.NOSE, "Tête"),
        "left_shoulder": (POSE_LM.LEFT_SHOULDER, "Épaule gauche"),
        "right_shoulder": (POSE_LM.RIGHT_SHOULDER, "Épaule droite"),
        "left_hip": (POSE_LM.LEFT_HIP, "Hanche gauche"),
        "right_hip": (POSE_LM.RIGHT_HIP, "Hanche droite"),
        "left_ankle": (POSE_LM.LEFT_ANKLE, "Cheville gauche"),
        "right_ankle": (POSE_LM.RIGHT_ANKLE, "Cheville droite"),
    }
    
    # Vérifier la visibilité des points clés
    visible_keypoints = []
    visibility_scores = []
    
    for key_name, (landmark_idx, label) in key_points.items():
        landmark = lm[landmark_idx.value]
        visibility = landmark.visibility
        
        visibility_scores.append(visibility)
        
        if visibility > min_visibility_threshold:
            visible_keypoints.append(key_name)
        else:
            if key_name == "nose":
                reasons.append("missing_head")
                tips.append("La tête n'est pas visible. Assurez-vous que la tête est entièrement dans l'image.")
            elif "ankle" in key_name:
                if "missing_legs" not in reasons:
                    reasons.append("missing_legs")
                    tips.append("Les jambes ne sont pas entièrement visibles. Assurez-vous que les pieds sont dans l'image.")
    
    # Calculer la visibilité moyenne
    avg_visibility = np.mean(visibility_scores) if visibility_scores else 0.0
    debug_info["visibility_avg"] = float(avg_visibility)
    debug_info["detected_keypoints"] = visible_keypoints
    
    # Vérifier la visibilité minimale
    if avg_visibility < min_visibility_threshold:
        reasons.append("low_confidence")
        tips.append("La détection de pose est de faible qualité. Améliorez l'éclairage et la posture.")
    
    # Vérifier que les points essentiels sont présents
    essential_points = ["nose", "left_ankle", "right_ankle"]
    missing_essential = [p for p in essential_points if p not in visible_keypoints]
    
    if missing_essential:
        if "nose" in missing_essential:
            if "missing_head" not in reasons:
                reasons.append("missing_head")
                tips.append("La tête doit être visible dans l'image.")
        if any("ankle" in p for p in missing_essential):
            if "missing_legs" not in reasons:
                reasons.append("missing_legs")
                tips.append("Les jambes doivent être entièrement visibles jusqu'aux chevilles.")
    
    # Vérifier la distance (personne trop proche ou trop loin)
    # Utiliser la hauteur du corps (nez -> chevilles) par rapport à la hauteur de l'image
    if "nose" in visible_keypoints and ("left_ankle" in visible_keypoints or "right_ankle" in visible_keypoints):
        nose = lm[POSE_LM.NOSE.value]
        if "left_ankle" in visible_keypoints:
            ankle = lm[POSE_LM.LEFT_ANKLE.value]
        else:
            ankle = lm[POSE_LM.RIGHT_ANKLE.value]
        
        body_height_ratio = abs(ankle.y - nose.y)  # Ratio de hauteur du corps
        debug_info["body_height_ratio"] = float(body_height_ratio)
        
        if body_height_ratio < 0.5:
            reasons.append("too_close")
            tips.append("Vous êtes trop proche de la caméra. Reculez pour que tout le corps soit visible.")
        elif body_height_ratio > 0.95:
            reasons.append("too_far")
            tips.append("Vous êtes trop loin. Approchez-vous pour une meilleure détection.")
    
    # Validation guidage (optionnel, si disponible)
    guidance_validate = _import_guidance()
    if guidance_validate:
        try:
            keypoints_dict = {
                "nose": lm[POSE_LM.NOSE.value] if "nose" in visible_keypoints else None,
                "left_ankle": lm[POSE_LM.LEFT_ANKLE.value] if "left_ankle" in visible_keypoints else None,
                "right_ankle": lm[POSE_LM.RIGHT_ANKLE.value] if "right_ankle" in visible_keypoints else None,
                "left_shoulder": lm[POSE_LM.LEFT_SHOULDER.value] if "left_shoulder" in visible_keypoints else None,
                "right_shoulder": lm[POSE_LM.RIGHT_SHOULDER.value] if "right_shoulder" in visible_keypoints else None,
                "left_hip": lm[POSE_LM.LEFT_HIP.value] if "left_hip" in visible_keypoints else None,
                "right_hip": lm[POSE_LM.RIGHT_HIP.value] if "right_hip" in visible_keypoints else None,
            }
            
            # Filtrer les None
            keypoints_dict = {k: v for k, v in keypoints_dict.items() if v is not None}
            
            if len(keypoints_dict) >= 4:  # Au moins 4 points pour la validation
                ok, details = guidance_validate(keypoints_dict, w, h)
                if not ok:
                    reasons.append("pose_not_centered")
                    tips.append("Positionnez-vous au centre de l'image.")
                    tips.append("Gardez une posture droite avec les épaules alignées.")
                    debug_info["guidance_details"] = details
        except Exception as e:
            logger.warning(f"Erreur lors de la validation guidage: {e}")
    
    # Déterminer le statut final
    if reasons:
        status = "invalid_photo"
    else:
        status = "ok"
        tips.append("Photo valide ! Vous pouvez procéder à l'analyse.")
    
    return {
        "status": status,
        "reasons": reasons,
        "tips": tips,
        "debug": debug_info
    }

