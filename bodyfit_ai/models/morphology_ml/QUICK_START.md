# 🚀 Quick Start Guide

## Step 1: Install Dependencies

```bash
cd bodyfit_ai/models/morphology_ml
pip install -r requirements.txt
```

## Step 2: Train the Model

```bash
python train_morphology_model.py
```

Expected output:
- Dataset loaded and validated
- Features created (ratios)
- Labels generated (rule-based)
- Model trained (RandomForest)
- Metrics saved to `artifacts/metrics.json`
- Model saved to `artifacts/rf_morphology.pkl`

## Step 3: Test Prediction

### Option A: CLI with JSON

```bash
python predict_morphology.py --input '{"ShoulderWidth": 45, "Waist": 30, "Hips": 38, "LegLength": 90, "TotalHeight": 175}'
```

### Option B: Python Script

```python
from predict_morphology import MorphologyPredictor

predictor = MorphologyPredictor()
result = predictor.predict({
    'ShoulderWidth': 45.0,  # cm (or inches, doesn't matter!)
    'Waist': 30.0,
    'Hips': 38.0,
    'LegLength': 90.0,
    'TotalHeight': 175.0
})

print(f"Morphology: {result['morphology']}")
print(f"Confidence: {result['confidence']:.2%}")
```

## Expected Results

After training, you should see:
- Test accuracy: ~90-95%
- All 5 classes (A/V/H/X/O) present
- Confusion matrix showing main confusions (e.g., V vs X)

## Troubleshooting

**Error: Dataset not found**
- Ensure you're in `bodyfit_ai/models/morphology_ml/`
- Check that `Body Measurements _ original_CSV.csv` exists in `bodyfit_ai/`

**Error: Model not found (during prediction)**
- Train the model first: `python train_morphology_model.py`

**Low accuracy**
- Check class distribution (should be balanced after removing UNK)
- Verify feature computation (ratios should be positive)


