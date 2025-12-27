"""
Cached singleton loader for MorphologyPredictor.

Uses @lru_cache to ensure the model is loaded only once per process.
"""
import sys
import json
import joblib
import numpy as np
from pathlib import Path
from functools import lru_cache
from typing import Dict, Optional, Tuple
from app.core.config import settings
from app.core.exceptions import AnalysisError
import logging

logger = logging.getLogger(__name__)

# Paths
BODYFIT_AI_PATH = Path(settings.BODYFIT_AI_PATH).resolve()
MORPHOLOGY_ML_PATH = BODYFIT_AI_PATH / "models" / "morphology_ml"
ARTIFACTS_DIR = MORPHOLOGY_ML_PATH / "artifacts"
MODEL_PATH = ARTIFACTS_DIR / "rf_morphology.pkl"
FEATURE_SCHEMA_PATH = ARTIFACTS_DIR / "feature_schema.json"


class MorphologyPredictor:
    """
    Lightweight predictor class for body morphology classification.
    
    This version avoids pandas in inference and uses numpy only.
    """
    
    def __init__(self, model_path: Optional[Path] = None, schema_path: Optional[Path] = None):
        """
        Initialize predictor by loading model and feature schema.
        
        Args:
            model_path: Path to trained model (.pkl file)
            schema_path: Path to feature schema (.json file)
        """
        if model_path is None:
            model_path = MODEL_PATH
        if schema_path is None:
            schema_path = FEATURE_SCHEMA_PATH
        
        if not model_path.exists():
            raise FileNotFoundError(f"Model not found: {model_path}")
        if not schema_path.exists():
            raise FileNotFoundError(f"Feature schema not found: {schema_path}")
        
        # Load model
        self.model = joblib.load(model_path)
        
        # Load feature schema
        with open(schema_path, 'r') as f:
            self.schema = json.load(f)
        
        self.feature_names = self.schema['feature_names']
        self.n_features = self.schema['n_features']
        self.model_classes = [str(c) for c in self.model.classes_]
        
        logger.info(f"Loaded morphology model: {len(self.feature_names)} features, {len(self.model_classes)} classes")
    
    def compute_features(self, measurements: Dict) -> np.ndarray:
        """
        Compute ratio-based features from raw measurements.
        
        Uses feature_schema.json to enforce exact feature order.
        No pandas dependency - pure numpy.
        
        Args:
            measurements: Dictionary with raw measurements
        
        Returns:
            2D numpy array (1 x n_features) in exact order from schema
        """
        # Build features list in exact order from schema
        features = []
        
        for feature_name in self.feature_names:
            if feature_name == "shoulder_to_hip_ratio":
                shoulder = measurements.get('ShoulderWidth')
                hips = measurements.get('Hips')
                if shoulder is None or hips is None or hips <= 0:
                    raise ValueError("Missing or invalid ShoulderWidth/Hips for shoulder_to_hip_ratio")
                features.append(shoulder / hips)
            
            elif feature_name == "waist_to_hip_ratio":
                waist = measurements.get('Waist')
                hips = measurements.get('Hips')
                if waist is None or hips is None or hips <= 0:
                    raise ValueError("Missing or invalid Waist/Hips for waist_to_hip_ratio")
                features.append(waist / hips)
            
            elif feature_name == "leg_to_height_ratio":
                leg_length = measurements.get('LegLength')
                total_height = measurements.get('TotalHeight')
                if leg_length is None or total_height is None or total_height <= 0:
                    raise ValueError("Missing or invalid LegLength/TotalHeight for leg_to_height_ratio")
                features.append(leg_length / total_height)
            
            elif feature_name == "belly_to_waist_ratio":
                belly = measurements.get('Belly')
                waist = measurements.get('Waist')
                if belly is not None and belly > 0 and waist is not None and waist > 0:
                    features.append(belly / waist)
                else:
                    features.append(np.nan)
            
            elif feature_name == "age":
                age = measurements.get('Age', measurements.get('age'))
                features.append(age if age is not None else np.nan)
            
            elif feature_name == "gender":
                gender = measurements.get('Gender', measurements.get('gender'))
                if gender is None:
                    features.append(np.nan)
                elif isinstance(gender, str):
                    features.append(1 if gender.upper() in ['M', 'MALE'] else 2)
                else:
                    features.append(float(gender))
            
            else:
                raise ValueError(f"Unknown feature name: {feature_name}")
        
        # Convert to numpy array and validate
        features_array = np.array(features, dtype=float)
        
        if len(features_array) != self.n_features:
            raise ValueError(
                f"Feature count mismatch: expected {self.n_features}, got {len(features_array)}"
            )
        
        return features_array.reshape(1, -1)
    
    def predict(self, measurements: Dict) -> Dict:
        """
        Predict morphology from raw measurements.
        
        Args:
            measurements: Dictionary with raw measurements
        
        Returns:
            Dictionary with:
                - morphology: predicted label (A/V/H/X/O)
                - confidence: max probability
                - probabilities: full probability distribution (aligned with model.classes_)
                - features: computed ratio features
        """
        # Compute features
        X = self.compute_features(measurements)
        
        # Handle NaN in optional features (fill with 0 for RandomForest)
        X_filled = np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)
        
        # Predict
        prediction = self.model.predict(X_filled)[0]
        probabilities = self.model.predict_proba(X_filled)[0]
        
        # Get confidence (max probability)
        confidence_numeric = float(np.max(probabilities))
        
        # Get probability distribution aligned with model.classes_
        prob_dict = {
            str(label): float(prob)
            for label, prob in zip(self.model.classes_, probabilities)
        }
        
        # Get feature values for debugging
        feature_dict = {
            name: float(val) if not np.isnan(val) else None
            for name, val in zip(self.feature_names, X[0])
        }
        
        return {
            'morphology': str(prediction),
            'confidence_numeric': confidence_numeric,
            'probabilities': prob_dict,
            'features': feature_dict
        }


@lru_cache(maxsize=1)
def get_morphology_predictor() -> MorphologyPredictor:
    """
    Get cached singleton instance of MorphologyPredictor.
    
    Uses @lru_cache to ensure the model is loaded only once per process.
    The cache is cleared on process restart.
    
    Returns:
        MorphologyPredictor instance
    """
    # Add morphology_ml to path if needed
    if str(MORPHOLOGY_ML_PATH) not in sys.path:
        sys.path.insert(0, str(MORPHOLOGY_ML_PATH))
    
    try:
        predictor = MorphologyPredictor()
        logger.info("MorphologyPredictor loaded successfully (cached)")
        return predictor
    except Exception as e:
        logger.error(f"Failed to load MorphologyPredictor: {e}", exc_info=True)
        raise AnalysisError(f"Failed to load morphology ML model: {e}")


def get_model_info() -> Dict:
    """
    Get information about the loaded model without loading it.
    
    Returns:
        Dictionary with model metadata
    """
    info = {
        "model_loaded": False,
        "model_classes": [],
        "features_expected_count": 0,
        "feature_names": [],
        "artifact_paths": {
            "model": str(MODEL_PATH),
            "schema": str(FEATURE_SCHEMA_PATH)
        },
        "artifacts_exist": {
            "model": MODEL_PATH.exists(),
            "schema": FEATURE_SCHEMA_PATH.exists()
        }
    }
    
    # Try to load schema to get feature info
    if FEATURE_SCHEMA_PATH.exists():
        try:
            with open(FEATURE_SCHEMA_PATH, 'r') as f:
                schema = json.load(f)
            info["features_expected_count"] = schema.get("n_features", 0)
            info["feature_names"] = schema.get("feature_names", [])
        except Exception as e:
            logger.warning(f"Could not read feature schema: {e}")
    
    # Try to get model info if loaded
    try:
        predictor = get_morphology_predictor()
        info["model_loaded"] = True
        info["model_classes"] = predictor.model_classes
    except Exception:
        pass
    
    return info

