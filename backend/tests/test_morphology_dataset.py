"""
ML Validation Test: Verify RandomForest model behavior on original dataset.

This test:
1. Loads the original CSV dataset used for training
2. Generates bootstrap labels using the same rules
3. Selects a sample of rows (20-30)
4. Tests ML predictions against bootstrap labels
5. Reports accuracy, confidence distribution, and edge cases
"""
import sys
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple

# Add backend to path
BACKEND_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(BACKEND_DIR))

# Import backend ML utilities
from app.ml.morphology_loader import get_morphology_predictor
from app.ml.ratio_utils import compute_ratios, compute_confidence_qualitative

# Import rules for bootstrap labeling
BODYFIT_AI_PATH = BACKEND_DIR.parent / "bodyfit_ai"
MORPHOLOGY_ML_PATH = BODYFIT_AI_PATH / "models" / "morphology_ml"
sys.path.insert(0, str(MORPHOLOGY_ML_PATH))

from rules import assign_morphology

# Paths
DATA_PATH = BODYFIT_AI_PATH / "Body Measurements _ original_CSV.csv"


def load_and_prepare_dataset() -> pd.DataFrame:
    """Load CSV and prepare measurements."""
    print("=" * 80)
    print("Loading Dataset")
    print("=" * 80)
    
    df = pd.read_csv(DATA_PATH)
    print(f"Dataset shape: {df.shape}")
    
    # Strip whitespace from column names
    df.columns = df.columns.str.strip()
    
    # Required columns
    required_cols = ['Gender', 'Age', 'ShoulderWidth', 'Waist', 'Hips', 'LegLength', 'TotalHeight']
    missing = [col for col in required_cols if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    
    # Clean data: remove rows with missing or invalid measurements
    for col in required_cols:
        df = df[df[col].notna()]
        df = df[df[col] > 0]
    
    print(f"Dataset after cleaning: {df.shape}")
    return df


def generate_bootstrap_labels(df: pd.DataFrame) -> pd.DataFrame:
    """Generate bootstrap labels using rule-based logic."""
    print("\n" + "=" * 80)
    print("Generating Bootstrap Labels")
    print("=" * 80)
    
    df = df.copy()
    
    # Compute ratio features (same as training)
    df['shoulder_to_hip_ratio'] = df['ShoulderWidth'] / df['Hips']
    df['waist_to_hip_ratio'] = df['Waist'] / df['Hips']
    df['leg_to_height_ratio'] = df['LegLength'] / df['TotalHeight']
    
    # Optional: belly_to_waist_ratio
    if 'Belly' in df.columns:
        valid_belly = (df['Belly'] > 0) & (df['Waist'] > 0)
        df['belly_to_waist_ratio'] = np.where(valid_belly, df['Belly'] / df['Waist'], np.nan)
    else:
        df['belly_to_waist_ratio'] = np.nan
    
    # Generate labels using rules
    labels = []
    confidences = []
    
    for idx, row in df.iterrows():
        features = {
            'shoulder_to_hip_ratio': row['shoulder_to_hip_ratio'],
            'waist_to_hip_ratio': row['waist_to_hip_ratio'],
            'leg_to_height_ratio': row['leg_to_height_ratio'],
        }
        
        if 'belly_to_waist_ratio' in df.columns and not pd.isna(row.get('belly_to_waist_ratio')):
            features['belly_to_waist_ratio'] = row['belly_to_waist_ratio']
        
        label, confidence = assign_morphology(row.to_dict(), features)
        labels.append(label)
        confidences.append(confidence)
    
    df['bootstrap_label'] = labels
    df['bootstrap_confidence'] = confidences
    
    # Remove UNK labels (ambiguous cases)
    initial_count = len(df)
    df = df[df['bootstrap_label'] != 'UNK']
    removed = initial_count - len(df)
    
    print(f"Generated labels for {len(df)} samples")
    print(f"Removed {removed} UNK cases")
    print(f"\nBootstrap label distribution:")
    print(df['bootstrap_label'].value_counts().sort_index())
    
    return df


def select_test_sample(df: pd.DataFrame, n_samples: int = 25) -> pd.DataFrame:
    """Select a stratified sample for testing."""
    print("\n" + "=" * 80)
    print(f"Selecting Test Sample (n={n_samples})")
    print("=" * 80)
    
    # Stratified sampling by bootstrap label
    # Suppress FutureWarning by selecting columns explicitly
    unique_labels = df['bootstrap_label'].unique()
    samples_per_label = max(1, n_samples // len(unique_labels))
    
    sample_dfs = []
    for label in unique_labels:
        label_df = df[df['bootstrap_label'] == label]
        n_to_sample = min(len(label_df), samples_per_label)
        if n_to_sample > 0:
            sample_dfs.append(label_df.sample(n_to_sample))
    
    sample_df = pd.concat(sample_dfs) if sample_dfs else df.sample(min(n_samples, len(df)))
    
    # If we need more samples, add randomly
    if len(sample_df) < n_samples:
        remaining = n_samples - len(sample_df)
        additional = df[~df.index.isin(sample_df.index)].sample(min(remaining, len(df) - len(sample_df)))
        sample_df = pd.concat([sample_df, additional])
    
    print(f"Selected {len(sample_df)} samples")
    print(f"Label distribution in sample:")
    print(sample_df['bootstrap_label'].value_counts().sort_index())
    
    return sample_df


def build_measurements_dict(row: pd.Series) -> Dict:
    """Build measurements dictionary for ML predictor."""
    measurements = {
        'ShoulderWidth': float(row['ShoulderWidth']),
        'Waist': float(row['Waist']),
        'Hips': float(row['Hips']),
        'LegLength': float(row['LegLength']),
        'TotalHeight': float(row['TotalHeight']),
    }
    
    # Optional: Age
    if 'Age' in row and pd.notna(row['Age']):
        measurements['Age'] = float(row['Age'])
    
    # Optional: Gender (convert to numeric if needed)
    if 'Gender' in row and pd.notna(row['Gender']):
        gender = row['Gender']
        if isinstance(gender, str):
            measurements['Gender'] = 1 if gender.upper() in ['M', 'MALE', '1'] else 2
        else:
            measurements['Gender'] = float(gender)
    
    # Optional: Belly
    if 'Belly' in row and pd.notna(row['Belly']) and row['Belly'] > 0:
        measurements['Belly'] = float(row['Belly'])
    
    return measurements


def compute_margin(probabilities: Dict[str, float]) -> float:
    """Compute margin (top1 - top2)."""
    sorted_probs = sorted(probabilities.values(), reverse=True)
    if len(sorted_probs) >= 2:
        return sorted_probs[0] - sorted_probs[1]
    return 0.0


def _test_morphology_predictions(df: pd.DataFrame) -> List[Dict]:
    """Test ML predictions on dataset sample."""
    print("\n" + "=" * 80)
    print("Testing ML Predictions")
    print("=" * 80)
    
    # Get predictor (singleton)
    predictor = get_morphology_predictor()
    
    results = []
    
    for idx, row in df.iterrows():
        # Build measurements
        measurements = build_measurements_dict(row)
        
        # Get bootstrap label
        true_label = row['bootstrap_label']
        
        # Compute ratios (using backend utility)
        ratios, ratio_error = compute_ratios(measurements)
        if ratio_error:
            print(f"WARNING: Row {idx} - Ratio error: {ratio_error}")
            continue
        
        # Predict using ML model
        try:
            ml_result = predictor.predict(measurements)
            
            predicted_label = ml_result['morphology']
            confidence_numeric = ml_result['confidence_numeric']
            probabilities = ml_result['probabilities']
            
            # Compute margin
            margin = compute_margin(probabilities)
            
            # Compute qualitative confidence
            confidence_qual = compute_confidence_qualitative(confidence_numeric, probabilities)
            
            # Check match
            is_match = (predicted_label == true_label)
            
            results.append({
                'row_idx': idx,
                'true_label': true_label,
                'predicted_label': predicted_label,
                'is_match': is_match,
                'confidence_numeric': confidence_numeric,
                'margin': margin,
                'confidence_qual': confidence_qual,
                'probabilities': probabilities,
                'ratios': ratios
            })
            
        except Exception as e:
            print(f"ERROR: Row {idx} - Prediction failed: {e}")
            continue
    
    return results


def print_test_report(results: List[Dict]):
    """Print detailed test report."""
    print("\n" + "=" * 80)
    print("TEST REPORT")
    print("=" * 80)
    
    if not results:
        print("No results to report!")
        return
    
    n_samples = len(results)
    matches = sum(1 for r in results if r['is_match'])
    accuracy = (matches / n_samples) * 100 if n_samples > 0 else 0
    
    # Confidence distribution
    high_conf = sum(1 for r in results if r['confidence_qual'] == 'high')
    medium_conf = sum(1 for r in results if r['confidence_qual'] == 'medium')
    low_conf = sum(1 for r in results if r['confidence_qual'] == 'low')
    
    # Average confidence
    avg_confidence = np.mean([r['confidence_numeric'] for r in results])
    avg_margin = np.mean([r['margin'] for r in results])
    
    # Summary
    print(f"\nSUMMARY")
    print(f"-" * 80)
    print(f"Total samples tested: {n_samples}")
    print(f"Exact matches: {matches} ({accuracy:.1f}%)")
    print(f"\nConfidence distribution:")
    print(f"  High:   {high_conf} ({high_conf/n_samples*100:.1f}%)")
    print(f"  Medium: {medium_conf} ({medium_conf/n_samples*100:.1f}%)")
    print(f"  Low:    {low_conf} ({low_conf/n_samples*100:.1f}%)")
    print(f"\nAverage confidence: {avg_confidence:.2%}")
    print(f"Average margin: {avg_margin:.3f}")
    
    # Detailed results
    print(f"\n" + "=" * 80)
    print("DETAILED RESULTS")
    print("=" * 80)
    print(f"{'Row':<6} {'True':<6} {'Pred':<6} {'Match':<6} {'Conf':<8} {'Margin':<8} {'Qual':<8}")
    print("-" * 80)
    
    for r in results:
        match_str = "OK" if r['is_match'] else "FAIL"
        print(f"{r['row_idx']:<6} {r['true_label']:<6} {r['predicted_label']:<6} {match_str:<6} "
              f"{r['confidence_numeric']:>6.2%} {r['margin']:>7.3f} {r['confidence_qual']:<8}")
    
    # Edge cases
    print(f"\n" + "=" * 80)
    print("EDGE CASES")
    print("=" * 80)
    
    # High confidence but wrong prediction
    high_wrong = [r for r in results if r['confidence_qual'] == 'high' and not r['is_match']]
    if high_wrong:
        print(f"\n[WARNING] High confidence but WRONG prediction ({len(high_wrong)} cases):")
        for r in high_wrong:
            print(f"  Row {r['row_idx']}: True={r['true_label']}, Pred={r['predicted_label']}, "
                  f"Conf={r['confidence_numeric']:.2%}, Margin={r['margin']:.3f}")
    else:
        print("\n[OK] No high-confidence wrong predictions")
    
    # Low confidence but correct prediction
    low_correct = [r for r in results if r['confidence_qual'] == 'low' and r['is_match']]
    if low_correct:
        print(f"\n[INFO] Low confidence but CORRECT prediction ({len(low_correct)} cases):")
        for r in low_correct:
            print(f"  Row {r['row_idx']}: True={r['true_label']}, Pred={r['predicted_label']}, "
                  f"Conf={r['confidence_numeric']:.2%}, Margin={r['margin']:.3f}")
    else:
        print("\n[OK] No low-confidence correct predictions")
    
    # Confusion matrix
    print(f"\n" + "=" * 80)
    print("CONFUSION MATRIX (Predicted vs True)")
    print("=" * 80)
    
    from collections import defaultdict
    confusion = defaultdict(lambda: defaultdict(int))
    for r in results:
        confusion[r['true_label']][r['predicted_label']] += 1
    
    labels = sorted(set(r['true_label'] for r in results) | set(r['predicted_label'] for r in results))
    true_pred_label = "True\\Pred"
    print(f"\n{true_pred_label:<10}", end="")
    for pred in labels:
        print(f"{pred:>6}", end="")
    print()
    print("-" * (10 + 6 * len(labels)))
    
    for true_label in labels:
        print(f"{true_label:<10}", end="")
        for pred_label in labels:
            count = confusion[true_label][pred_label]
            print(f"{count:>6}", end="")
        print()


def main():
    """Main test execution."""
    print("\n" + "=" * 80)
    print("ML MORPHOLOGY VALIDATION TEST")
    print("=" * 80)
    print(f"Dataset: {DATA_PATH}")
    print(f"Model: Backend MorphologyPredictor (singleton)")
    print()
    
    try:
        # Step 1: Load dataset
        df = load_and_prepare_dataset()
        
        # Step 2: Generate bootstrap labels
        df = generate_bootstrap_labels(df)
        
        # Step 3: Select test sample
        test_df = select_test_sample(df, n_samples=25)
        
        # Step 4: Test predictions
        results = _test_morphology_predictions(test_df)
        
        # Step 5: Print report
        print_test_report(results)
        
        print("\n" + "=" * 80)
        print("TEST COMPLETE")
        print("=" * 80)
        
    except Exception as e:
        print(f"\n[ERROR] TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())

