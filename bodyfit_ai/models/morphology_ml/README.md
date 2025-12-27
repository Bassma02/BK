# Body Morphology Classification - ML Pipeline

Complete, reproducible ML pipeline for classifying body morphology (A/V/H/X/O) using RandomForestClassifier.

## 📋 Overview

This module implements a **scientifically sound, unit-invariant** morphology classification system:

1. **Dataset** → Load measurements (inches)
2. **Feature Engineering** → Compute ratio-based features (unit-invariant)
3. **Label Bootstrapping** → Generate labels using interpretable rules (weak supervision)
4. **ML Training** → Train RandomForestClassifier to learn robust approximation of rules
5. **Prediction** → Predict morphology with confidence scores

### Why Ratios?

**Ratios are unit-invariant**:
- Dataset measurements: **inches**
- MediaPipe outputs: **centimeters** or normalized coordinates
- **No conversion needed** - ratios work with both!

Example:
- `shoulder_to_hip_ratio = ShoulderWidth / Hips`
- If ShoulderWidth=45cm, Hips=38cm → ratio = 1.18
- If ShoulderWidth=18in, Hips=15in → ratio = 1.20 (similar!)

## 🏗️ Project Structure

```
morphology_ml/
├── train_morphology_model.py    # Training script
├── predict_morphology.py         # Prediction script (CLI + importable)
├── rules.py                     # Rule-based labeling (bootstrapping)
├── requirements.txt             # Dependencies
├── README.md                    # This file
└── artifacts/                   # Generated after training
    ├── rf_morphology.pkl        # Trained model
    ├── feature_schema.json      # Feature names and order
    └── metrics.json             # Training metrics
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Train the Model

```bash
python train_morphology_model.py
```

This will:
- Load dataset from `bodyfit_ai/Body Measurements _ original_CSV.csv`
- Create ratio-based features
- Generate labels using rules
- Train RandomForestClassifier
- Save model and metrics to `artifacts/`

### 3. Make Predictions

#### CLI - Single Prediction (JSON)

```bash
python predict_morphology.py --input '{"ShoulderWidth": 45, "Waist": 30, "Hips": 38, "LegLength": 90, "TotalHeight": 175}'
```

#### CLI - Batch Prediction (CSV)

```bash
python predict_morphology.py --csv measurements.csv --output predictions.csv
```

#### Python Module (for FastAPI)

```python
from predict_morphology import MorphologyPredictor

predictor = MorphologyPredictor()
result = predictor.predict({
    'ShoulderWidth': 45.0,
    'Waist': 30.0,
    'Hips': 38.0,
    'LegLength': 90.0,
    'TotalHeight': 175.0
})

print(f"Morphology: {result['morphology']}")
print(f"Confidence: {result['confidence']}")
```

## 📊 Dataset

**File**: `bodyfit_ai/Body Measurements _ original_CSV.csv`

**Required Columns**:
- `Gender` (1=M, 2=F)
- `Age`
- `ShoulderWidth` (inches)
- `Waist` (inches)
- `Hips` (inches)
- `LegLength` (inches)
- `TotalHeight` (inches)

**Optional Columns**:
- `Belly` (inches) - used for belly_to_waist_ratio

## 🔬 Feature Engineering

All features are **ratio-based** (unit-invariant):

### Core Features (Mandatory)

1. **shoulder_to_hip_ratio** = ShoulderWidth / Hips
2. **waist_to_hip_ratio** = Waist / Hips
3. **leg_to_height_ratio** = LegLength / TotalHeight

### Optional Features

4. **belly_to_waist_ratio** = Belly / Waist (if Belly column exists)
5. **age** = Age (numeric)
6. **gender** = Gender (1=M, 2=F)

**No raw lengths are used** - only ratios ensure compatibility with MediaPipe outputs.

## 🏷️ Label Generation (Rule-Based Bootstrapping)

Labels are generated using **interpretable rules** (weak supervision):

### Rule Definitions

- **V Shape** (Triangle Inverted):
  - `shoulder_to_hip_ratio >= 1.08` AND `waist_to_hip_ratio >= 0.85`
  
- **A Shape** (Triangle / Pear):
  - `shoulder_to_hip_ratio <= 0.92` AND `waist_to_hip_ratio >= 0.85`
  
- **X Shape** (Hourglass):
  - `0.95 <= shoulder_to_hip_ratio <= 1.05` AND `waist_to_hip_ratio <= 0.80`
  
- **H Shape** (Rectangle):
  - `0.95 <= shoulder_to_hip_ratio <= 1.05` AND `0.80 < waist_to_hip_ratio < 0.90`
  
- **O Shape** (Oval / Apple):
  - `waist_to_hip_ratio >= 0.90`

### Why Rules?

The ML model learns a **robust approximation** of these rules to:
- Generalize better to noisy real-world inputs from MediaPipe
- Handle edge cases and ambiguous measurements
- Provide confidence scores (probabilities)

Ambiguous cases are labeled `UNK` and removed from training.

## 🤖 Model

**Algorithm**: RandomForestClassifier (scikit-learn)

**Configuration**:
```python
RandomForestClassifier(
    n_estimators=300,
    max_depth=None,
    min_samples_leaf=2,
    random_state=42,
    class_weight='balanced'  # Handle class imbalance
)
```

**Training**:
- Train/Test split: 80% / 20% (stratified)
- No StandardScaler (tree-based models don't need it)

**Evaluation Metrics**:
- Accuracy
- Macro F1-score
- Classification report
- Normalized confusion matrix

## 📈 Output

After training, `artifacts/metrics.json` contains:

```json
{
  "train_accuracy": 0.95,
  "test_accuracy": 0.92,
  "test_f1_macro": 0.91,
  "n_train": 560,
  "n_test": 140,
  "classes": ["A", "H", "O", "V", "X"],
  "confusion_matrix": [...],
  "confusion_matrix_normalized": [...]
}
```

## 🔮 Prediction Output

```python
{
    'morphology': 'V',
    'confidence': 0.87,
    'probabilities': {
        'A': 0.02,
        'H': 0.05,
        'O': 0.03,
        'V': 0.87,
        'X': 0.03
    },
    'features': {
        'shoulder_to_hip_ratio': 1.18,
        'waist_to_hip_ratio': 0.79,
        'leg_to_height_ratio': 0.51
    }
}
```

## 🔄 Integration with FastAPI

```python
# backend/app/services/morphology_ml_service.py
from pathlib import Path
import sys

# Add morphology_ml to path
ml_path = Path(__file__).parent.parent.parent.parent / "bodyfit_ai" / "models" / "morphology_ml"
sys.path.insert(0, str(ml_path))

from predict_morphology import MorphologyPredictor

_predictor = None

def get_morphology_predictor():
    global _predictor
    if _predictor is None:
        _predictor = MorphologyPredictor()
    return _predictor

def predict_morphology_from_measurements(measurements: dict) -> dict:
    """Predict morphology from MediaPipe measurements (in cm)."""
    predictor = get_morphology_predictor()
    return predictor.predict(measurements)
```

## ✅ Academic Requirements

This solution is:
- ✅ **Explainable**: Rule-based labeling + interpretable RandomForest
- ✅ **Unit-independent**: Ratio-based features work with any units
- ✅ **Reproducible**: Fixed random_state, versioned dependencies
- ✅ **No deep learning**: Only RandomForest (scikit-learn)
- ✅ **No black-box logic**: All steps are documented and transparent
- ✅ **Scientifically sound**: Based on anthropometric ratios

## 📚 References

- ISO 7250: Basic human body measurements for technological design
- Anthropometric classification standards
- RandomForest: Breiman, L. (2001). "Random Forests"

## 🐛 Troubleshooting

### Model not found
```bash
# Train the model first
python train_morphology_model.py
```

### Feature count mismatch
- Ensure all required measurements are provided
- Check that feature schema matches model expectations

### Low confidence predictions
- Verify measurements are valid (positive, non-zero)
- Check if measurements are in correct units (doesn't matter for ratios, but values should be reasonable)

## 📝 License

Part of BodyFit AI project.


