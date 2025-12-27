"""
Train RandomForestClassifier for body morphology classification.

This script:
1. Loads the dataset (CSV with measurements in inches)
2. Creates ratio-based features (unit-invariant)
3. Generates labels using rule-based bootstrapping
4. Trains a RandomForestClassifier
5. Evaluates and saves the model
"""
import pandas as pd
import numpy as np
from pathlib import Path
import json
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score
)
from rules import assign_morphology
import warnings
warnings.filterwarnings('ignore')

# Paths
BASE_DIR = Path(__file__).parent
# Dataset is in bodyfit_ai/ root directory
# From morphology_ml/ -> models/ -> bodyfit_ai/ -> Body Measurements _ original_CSV.csv
DATA_PATH = BASE_DIR.parent.parent / "Body Measurements _ original_CSV.csv"
ARTIFACTS_DIR = BASE_DIR / "artifacts"
ARTIFACTS_DIR.mkdir(exist_ok=True)

MODEL_PATH = ARTIFACTS_DIR / "rf_morphology.pkl"
FEATURE_SCHEMA_PATH = ARTIFACTS_DIR / "feature_schema.json"
METRICS_PATH = ARTIFACTS_DIR / "metrics.json"


def load_and_validate_dataset() -> pd.DataFrame:
    """Load CSV and validate required columns."""
    print("=" * 60)
    print("STEP 1: Loading Dataset")
    print("=" * 60)
    
    df = pd.read_csv(DATA_PATH)
    print(f"Dataset shape: {df.shape}")
    print(f"Columns: {list(df.columns)}")
    
    # Strip whitespace from column names (CSV may have trailing spaces)
    df.columns = df.columns.str.strip()
    print(f"Columns after stripping: {list(df.columns)}")
    
    # Required columns
    required_cols = [
        'Gender', 'Age', 'ShoulderWidth', 'Waist', 'Hips',
        'LegLength', 'TotalHeight'
    ]
    
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")
    
    print(f"[OK] All required columns present")
    
    # Handle missing values
    print(f"\nMissing values before cleaning:")
    print(df[required_cols].isnull().sum())
    
    # Drop rows with critical missing values
    df = df.dropna(subset=['ShoulderWidth', 'Waist', 'Hips', 'TotalHeight'])
    
    # Impute median for Age and LegLength if missing
    if 'Age' in df.columns:
        df['Age'] = df['Age'].fillna(df['Age'].median())
    if 'LegLength' in df.columns:
        df['LegLength'] = df['LegLength'].fillna(df['LegLength'].median())
    
    print(f"\nDataset shape after cleaning: {df.shape}")
    print(f"Missing values after cleaning:")
    print(df[required_cols].isnull().sum())
    
    return df


def encode_gender(df: pd.DataFrame) -> pd.DataFrame:
    """Encode Gender: M/F → 1/2, or keep numeric if already encoded."""
    df = df.copy()
    
    if df['Gender'].dtype == 'object':
        # String encoding: M=1, F=2
        df['Gender'] = df['Gender'].map({'M': 1, 'F': 2, 'm': 1, 'f': 2})
    else:
        # Already numeric, keep as is (assuming 1=M, 2=F)
        pass
    
    # Fill any remaining NaN with mode
    if df['Gender'].isnull().any():
        df['Gender'] = df['Gender'].fillna(df['Gender'].mode()[0])
    
    return df


def create_ratio_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Create ratio-based features (unit-invariant).
    
    These ratios work with both inches (dataset) and centimeters (MediaPipe).
    """
    print("\n" + "=" * 60)
    print("STEP 2: Feature Engineering (Ratio-Based)")
    print("=" * 60)
    
    df = df.copy()
    
    # Core ratios (MANDATORY)
    df['shoulder_to_hip_ratio'] = df['ShoulderWidth'] / df['Hips']
    df['waist_to_hip_ratio'] = df['Waist'] / df['Hips']
    df['leg_to_height_ratio'] = df['LegLength'] / df['TotalHeight']
    
    # Optional: belly_to_waist_ratio (if Belly column exists)
    belly_col = 'Belly' if 'Belly' in df.columns else None
    if belly_col is None:
        # Try with space
        for col in df.columns:
            if 'belly' in col.lower():
                belly_col = col
                break
    
    if belly_col and belly_col in df.columns:
        # Only compute if both values are valid
        valid_belly = (df[belly_col] > 0) & (df['Waist'] > 0)
        df['belly_to_waist_ratio'] = np.where(
            valid_belly,
            df[belly_col] / df['Waist'],
            np.nan
        )
    else:
        df['belly_to_waist_ratio'] = np.nan
    
    # Optional: Age and Gender (keep as numeric features)
    if 'Age' in df.columns:
        df['age'] = df['Age']
    if 'Gender' in df.columns:
        df['gender'] = df['Gender']
    
    # Remove invalid ratios (negative or infinite)
    ratio_cols = [
        'shoulder_to_hip_ratio', 'waist_to_hip_ratio',
        'leg_to_height_ratio', 'belly_to_waist_ratio'
    ]
    
    for col in ratio_cols:
        if col in df.columns:
            df = df[df[col] > 0]
            df = df[np.isfinite(df[col])]
    
    print(f"[OK] Created ratio features")
    print(f"Features: {[col for col in df.columns if 'ratio' in col or col in ['age', 'gender']]}")
    
    return df


def generate_labels(df: pd.DataFrame) -> pd.DataFrame:
    """
    Generate morphology labels using rule-based bootstrapping.
    """
    print("\n" + "=" * 60)
    print("STEP 3: Label Generation (Rule-Based Bootstrapping)")
    print("=" * 60)
    
    df = df.copy()
    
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
    
    df['morphology'] = labels
    df['rule_confidence'] = confidences
    
    # Remove UNK labels (ambiguous cases)
    initial_count = len(df)
    df = df[df['morphology'] != 'UNK']
    removed_count = initial_count - len(df)
    
    print(f"[OK] Generated labels")
    print(f"Removed {removed_count} UNK cases")
    print(f"\nClass distribution:")
    print(df['morphology'].value_counts().sort_index())
    print(f"\nConfidence distribution:")
    print(df['rule_confidence'].value_counts())
    
    return df


def prepare_training_data(df: pd.DataFrame) -> tuple:
    """
    Prepare X (features) and y (target) for training.
    """
    print("\n" + "=" * 60)
    print("STEP 4: Preparing Training Data")
    print("=" * 60)
    
    # Feature columns (in specific order for consistency)
    feature_cols = [
        'shoulder_to_hip_ratio',
        'waist_to_hip_ratio',
        'leg_to_height_ratio',
    ]
    
    # Add optional features if available
    if 'belly_to_waist_ratio' in df.columns:
        feature_cols.append('belly_to_waist_ratio')
    if 'age' in df.columns:
        feature_cols.append('age')
    if 'gender' in df.columns:
        feature_cols.append('gender')
    
    # Remove rows with any missing features
    df_clean = df[feature_cols + ['morphology']].dropna()
    
    X = df_clean[feature_cols].values
    y = df_clean['morphology'].values
    
    print(f"[OK] Prepared {len(X)} samples with {len(feature_cols)} features")
    print(f"Features: {feature_cols}")
    print(f"Target classes: {sorted(set(y))}")
    
    # Save feature schema for prediction script
    feature_schema = {
        'feature_names': feature_cols,
        'feature_order': list(range(len(feature_cols))),
        'n_features': len(feature_cols)
    }
    
    with open(FEATURE_SCHEMA_PATH, 'w') as f:
        json.dump(feature_schema, f, indent=2)
    
    print(f"[OK] Saved feature schema to {FEATURE_SCHEMA_PATH}")
    
    return X, y, feature_cols


def train_model(X, y, feature_cols):
    """
    Train RandomForestClassifier with stratified split.
    """
    print("\n" + "=" * 60)
    print("STEP 5: Training RandomForestClassifier")
    print("=" * 60)
    
    # Stratified train/test split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y,
        test_size=0.2,
        random_state=42,
        stratify=y
    )
    
    print(f"Train set: {len(X_train)} samples")
    print(f"Test set: {len(X_test)} samples")
    
    # Train RandomForestClassifier
    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=None,
        min_samples_leaf=2,
        random_state=42,
        class_weight='balanced',  # Handle class imbalance
        n_jobs=-1
    )
    
    print("Training model...")
    model.fit(X_train, y_train)
    
    # Predictions
    y_train_pred = model.predict(X_train)
    y_test_pred = model.predict(X_test)
    
    # Metrics
    train_acc = accuracy_score(y_train, y_train_pred)
    test_acc = accuracy_score(y_test, y_test_pred)
    test_f1_macro = f1_score(y_test, y_test_pred, average='macro')
    
    print(f"\n[OK] Training complete")
    print(f"Train accuracy: {train_acc:.4f}")
    print(f"Test accuracy: {test_acc:.4f}")
    print(f"Test F1 (macro): {test_f1_macro:.4f}")
    
    # Classification report
    print("\n" + "=" * 60)
    print("Classification Report (Test Set)")
    print("=" * 60)
    print(classification_report(y_test, y_test_pred))
    
    # Confusion matrix
    cm = confusion_matrix(y_test, y_test_pred)
    cm_normalized = cm.astype('float') / cm.sum(axis=1)[:, np.newaxis]
    
    print("\nConfusion Matrix (Normalized)")
    print("=" * 60)
    classes = sorted(set(y))
    print("     " + " ".join(f"{c:>6}" for c in classes))
    for i, c in enumerate(classes):
        print(f"{c:>3} " + " ".join(f"{cm_normalized[i,j]:6.3f}" for j in range(len(classes))))
    
    # Analyze main confusions
    print("\nMain Confusions:")
    for i, true_class in enumerate(classes):
        for j, pred_class in enumerate(classes):
            if i != j and cm[i, j] > 0:
                print(f"  {true_class} -> {pred_class}: {cm[i, j]} cases ({cm_normalized[i, j]:.2%})")
    
    # Save metrics
    metrics = {
        'train_accuracy': float(train_acc),
        'test_accuracy': float(test_acc),
        'test_f1_macro': float(test_f1_macro),
        'n_train': int(len(X_train)),
        'n_test': int(len(X_test)),
        'n_features': int(len(feature_cols)),
        'classes': sorted(set(y)),
        'class_distribution_train': {k: int(v) for k, v in zip(*np.unique(y_train, return_counts=True))},
        'class_distribution_test': {k: int(v) for k, v in zip(*np.unique(y_test, return_counts=True))},
        'confusion_matrix': cm.tolist(),
        'confusion_matrix_normalized': cm_normalized.tolist()
    }
    
    with open(METRICS_PATH, 'w') as f:
        json.dump(metrics, f, indent=2)
    
    print(f"\n[OK] Saved metrics to {METRICS_PATH}")
    
    # Save model
    joblib.dump(model, MODEL_PATH)
    print(f"[OK] Saved model to {MODEL_PATH}")
    
    return model, X_test, y_test, metrics


def main():
    """Main training pipeline."""
    print("\n" + "=" * 60)
    print("BODY MORPHOLOGY CLASSIFICATION - ML TRAINING")
    print("=" * 60)
    print(f"Dataset: {DATA_PATH}")
    print(f"Artifacts: {ARTIFACTS_DIR}")
    print()
    
    # Step 1: Load dataset
    df = load_and_validate_dataset()
    
    # Step 2: Encode gender
    df = encode_gender(df)
    
    # Step 3: Create ratio features
    df = create_ratio_features(df)
    
    # Step 4: Generate labels
    df = generate_labels(df)
    
    # Step 5: Prepare training data
    X, y, feature_cols = prepare_training_data(df)
    
    # Step 6: Train model
    model, X_test, y_test, metrics = train_model(X, y, feature_cols)
    
    print("\n" + "=" * 60)
    print("[SUCCESS] TRAINING COMPLETE")
    print("=" * 60)
    print(f"Model saved: {MODEL_PATH}")
    print(f"Feature schema: {FEATURE_SCHEMA_PATH}")
    print(f"Metrics: {METRICS_PATH}")
    print("\nYou can now use predict_morphology.py for predictions.")


if __name__ == "__main__":
    main()

