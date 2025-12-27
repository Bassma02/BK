"""
Loader singleton pour MediaPipe (optimisation performance)
"""
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

_pose_instance = None

def get_mediapipe_pose():
    """
    Retourne l'instance singleton MediaPipe Pose.
    
    L'instance est créée une seule fois et réutilisée pour toutes les requêtes,
    ce qui améliore significativement les performances.
    
    Returns:
        mp.solutions.pose.Pose: Instance MediaPipe Pose
    """
    global _pose_instance
    
    if _pose_instance is None:
        # Import lazy pour éviter erreurs au démarrage
        # NOTE: Nécessite Python 3.11 (ou 3.10) - Python 3.12 non supporté
        import mediapipe as mp
        logger.info("Initialisation MediaPipe Pose (singleton)")
        _pose_instance = mp.solutions.pose.Pose(
            static_image_mode=True,
            model_complexity=settings.MEDIAPIPE_MODEL_COMPLEXITY,
            enable_segmentation=False,
            min_detection_confidence=settings.MEDIAPIPE_MIN_DETECTION_CONFIDENCE,
            min_tracking_confidence=settings.MEDIAPIPE_MIN_TRACKING_CONFIDENCE
        )
        logger.info("MediaPipe Pose initialisé")
    
    return _pose_instance

def get_pose_landmark():
    """
    Retourne l'enum PoseLandmark de MediaPipe.
    
    Returns:
        mp.solutions.pose.PoseLandmark: Enum des landmarks
    """
    # NOTE: Nécessite Python 3.11 (ou 3.10) - Python 3.12 non supporté
    # Utiliser la même approche que get_mediapipe_pose() qui fonctionne
    import mediapipe as mp
    return mp.solutions.pose.PoseLandmark

def reset_mediapipe_instance():
    """
    Réinitialise l'instance MediaPipe (utile pour les tests).
    """
    global _pose_instance
    if _pose_instance is not None:
        _pose_instance.close()
        _pose_instance = None
        logger.info("Instance MediaPipe réinitialisée")

