"""
Predict body morphology using trained RandomForestClassifier.

This module can be used both as a CLI tool and as an importable Python module
for FastAPI integration.
"""
import json
import joblib
import numpy as np
import pandas as pd
import argparse
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Paths
BASE_DIR = Path(__file__).parent
ARTIFACTS_DIR = BASE_DIR / "artifacts"
MODEL_PATH = ARTIFACTS_DIR / "rf_morphology.pkl"
FEATURE_SCHEMA_PATH = ARTIFACTS_DIR / "feature_schema.json"


class MorphologyPredictor:
    """
    Predictor class for body morphology classification.
    
    This class can be imported and used in FastAPI endpoints.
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
        
        # Logging optionnel (peut être désactivé pour production)
        # print(f"[OK] Loaded model from {model_path}")
        # print(f"[OK] Loaded feature schema: {len(self.feature_names)} features")
    
    def compute_features(self, measurements: Dict) -> np.ndarray:
        """
        Compute ratio-based features from raw measurements.
        
        Args:
            measurements: Dictionary with raw measurements:
                - ShoulderWidth (required)
                - Waist (required)
                - Hips (required)
                - LegLength (required)
                - TotalHeight (required)
                - Belly (optional)
                - Age (optional)
                - Gender (optional, 1=M, 2=F)
        
        Returns:
            numpy array of features in the exact order expected by the model
        """
        features = []
        
        # Core ratios (MANDATORY)
        shoulder = measurements.get('ShoulderWidth')
        waist = measurements.get('Waist')
        hips = measurements.get('Hips')
        leg_length = measurements.get('LegLength')
        total_height = measurements.get('TotalHeight')
        
        # Validate required measurements
        required = {'ShoulderWidth': shoulder, 'Waist': waist, 
                   'Hips': hips, 'LegLength': leg_length, 'TotalHeight': total_height}
        missing = [k for k, v in required.items() if v is None or v <= 0]
        if missing:
            raise ValueError(f"Missing or invalid required measurements: {missing}")
        
        # Compute ratios
        shoulder_to_hip = shoulder / hips
        waist_to_hip = waist / hips
        leg_to_height = leg_length / total_height
        
        features.append(shoulder_to_hip)
        features.append(waist_to_hip)
        features.append(leg_to_height)
        
        # Optional: belly_to_waist_ratio
        if 'belly_to_waist_ratio' in self.feature_names:
            belly = measurements.get('Belly')
            if belly is not None and belly > 0 and waist > 0:
                belly_to_waist = belly / waist
            else:
                belly_to_waist = np.nan
            features.append(belly_to_waist)
        
        # Optional: age
        if 'age' in self.feature_names:
            age = measurements.get('Age', measurements.get('age'))
            features.append(age if age is not None else np.nan)
        
        # Optional: gender
        if 'gender' in self.feature_names:
            gender = measurements.get('Gender', measurements.get('gender'))
            if gender is None:
                gender = np.nan
            elif isinstance(gender, str):
                gender = 1 if gender.upper() in ['M', 'MALE'] else 2
            features.append(gender)
        
        # Convert to numpy array
        features_array = np.array(features, dtype=float)
        
        # Validate feature count
        if len(features_array) != self.n_features:
            raise ValueError(
                f"Feature count mismatch: expected {self.n_features}, "
                f"got {len(features_array)}"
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
                - probabilities: full probability distribution
                - features: computed ratio features
        """
        # Compute features
        X = self.compute_features(measurements)
        
        # Handle NaN in optional features (impute with median if needed)
        # For now, we'll use the model's handling (RandomForest can handle NaN in some cases)
        # But to be safe, we'll fill with 0 for optional features
        X_filled = np.nan_to_num(X, nan=0.0)
        
        # Predict
        prediction = self.model.predict(X_filled)[0]
        probabilities = self.model.predict_proba(X_filled)[0]
        
        # Get confidence (max probability)
        confidence = float(np.max(probabilities))
        
        # Get probability distribution
        prob_dict = {
            label: float(prob)
            for label, prob in zip(self.model.classes_, probabilities)
        }
        
        # Get feature values for debugging
        feature_dict = {
            name: float(val)
            for name, val in zip(self.feature_names, X[0])
        }
        
        return {
            'morphology': str(prediction),
            'confidence': confidence,
            'probabilities': prob_dict,
            'features': feature_dict
        }


def predict_from_dict(measurements: Dict) -> Dict:
    """
    Convenience function for single prediction.
    
    This function can be imported and used directly.
    
    Args:
        measurements: Dictionary with raw measurements
    
    Returns:
        Prediction dictionary
    """
    predictor = MorphologyPredictor()
    return predictor.predict(measurements)


def predict_from_csv(csv_path: Path) -> pd.DataFrame:
    """
    Predict morphology for all rows in a CSV file.
    
    Args:
        csv_path: Path to CSV file with measurements
    
    Returns:
        DataFrame with predictions added
    """
    df = pd.read_csv(csv_path)
    predictor = MorphologyPredictor()
    
    predictions = []
    for idx, row in df.iterrows():
        try:
            measurements = row.to_dict()
            pred = predictor.predict(measurements)
            predictions.append(pred)
        except Exception as e:
            print(f"Error predicting row {idx}: {e}")
            predictions.append({
                'morphology': 'ERROR',
                'confidence': 0.0,
                'probabilities': {},
                'features': {}
            })
    
    # Add predictions to dataframe
    df['predicted_morphology'] = [p['morphology'] for p in predictions]
    df['prediction_confidence'] = [p['confidence'] for p in predictions]
    
    return df


def main():
    """CLI interface for predictions."""
    parser = argparse.ArgumentParser(
        description='Predict body morphology from measurements'
    )
    parser.add_argument(
        '--input',
        type=str,
        help='Input: JSON string with measurements OR path to CSV file'
    )
    parser.add_argument(
        '--csv',
        type=str,
        help='Path to CSV file with measurements (alternative to --input)'
    )
    parser.add_argument(
        '--output',
        type=str,
        help='Output CSV path (only used with --csv)'
    )
    
    args = parser.parse_args()
    
    if args.csv:
        # CSV mode
        csv_path = Path(args.csv)
        if not csv_path.exists():
            print(f"[ERROR] CSV file not found: {csv_path}")
            return
        
        print(f"[INFO] Processing CSV: {csv_path}")
        df = predict_from_csv(csv_path)
        
        if args.output:
            output_path = Path(args.output)
            df.to_csv(output_path, index=False)
            print(f"[OK] Saved predictions to {output_path}")
        else:
            print("\nPredictions:")
            print(df[['predicted_morphology', 'prediction_confidence']].head(10))
    
    elif args.input:
        # JSON mode
        try:
            if args.input.startswith('{'):
                # JSON string
                measurements = json.loads(args.input)
            else:
                # JSON file path
                with open(args.input, 'r') as f:
                    measurements = json.load(f)
        except Exception as e:
            print(f"[ERROR] Error parsing input: {e}")
            return
        
        print("[INFO] Predicting morphology...")
        predictor = MorphologyPredictor()
        result = predictor.predict(measurements)
        
        print("\n" + "=" * 60)
        print("PREDICTION RESULT")
        print("=" * 60)
        print(f"Morphology: {result['morphology']}")
        print(f"Confidence: {result['confidence']:.4f}")
        print("\nProbability Distribution:")
        for label, prob in sorted(result['probabilities'].items()):
            print(f"  {label}: {prob:.4f}")
        print("\nComputed Features:")
        for name, val in result['features'].items():
            print(f"  {name}: {val:.4f}")
    
    else:
        # Interactive mode
        print("=" * 60)
        print("BODY MORPHOLOGY PREDICTION")
        print("=" * 60)
        print("\nEnter measurements (or press Enter for example):")
        
        example = {
            'ShoulderWidth': 45.0,
            'Waist': 30.0,
            'Hips': 38.0,
            'LegLength': 90.0,
            'TotalHeight': 175.0
        }
        
        print(f"\nExample: {json.dumps(example, indent=2)}")
        print("\nOr provide a JSON string:")
        
        user_input = input().strip()
        
        if not user_input:
            measurements = example
        else:
            try:
                measurements = json.loads(user_input)
            except:
                print("❌ Invalid JSON")
                return
        
        predictor = MorphologyPredictor()
        result = predictor.predict(measurements)
        
        print("\n" + "=" * 60)
        print("PREDICTION RESULT")
        print("=" * 60)
        print(f"Morphology: {result['morphology']}")
        print(f"Confidence: {result['confidence']:.4f}")
        print("\nProbability Distribution:")
        for label, prob in sorted(result['probabilities'].items()):
            print(f"  {label}: {prob:.4f}")


if __name__ == "__main__":
    main()

