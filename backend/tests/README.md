# Backend Tests

## ML Morphology Dataset Validation Test

### `test_morphology_dataset.py`

Validates the trained RandomForest model against the original training dataset.

#### What it does:

1. **Loads the original CSV dataset** used for training
2. **Generates bootstrap labels** using the same rule-based logic
3. **Selects a stratified sample** (25 rows, balanced across all morphology classes)
4. **Tests ML predictions** using the backend `MorphologyPredictor`
5. **Compares predictions** with bootstrap labels
6. **Reports detailed metrics**:
   - Accuracy (% exact matches)
   - Confidence distribution (high/medium/low)
   - Average confidence and margin
   - Edge cases (high confidence wrong, low confidence correct)
   - Confusion matrix

#### Usage:

```bash
cd backend
.\venv311\Scripts\python.exe tests\test_morphology_dataset.py
```

#### Expected Output:

- **Accuracy**: ~95-98% (model should match bootstrap labels closely)
- **Confidence**: Mostly high/medium (few low confidence cases)
- **Edge Cases**: Should be minimal (no high-confidence wrong predictions)

#### Sample Results:

```
Total samples tested: 25
Exact matches: 24 (96.0%)

Confidence distribution:
  High:   17 (68.0%)
  Medium: 8 (32.0%)
  Low:    0 (0.0%)

Average confidence: 82.58%
Average margin: 0.714
```

#### Key Features:

- ✅ Uses backend ML utilities (`get_morphology_predictor`, `compute_ratios`, `compute_confidence_qualitative`)
- ✅ No pandas in inference (numpy only)
- ✅ Uses `feature_schema.json` for feature order
- ✅ Aligns probabilities with `model.classes_`
- ✅ Comprehensive reporting with edge case detection

#### Notes:

- The test uses the same bootstrap labeling logic as training
- Bootstrap labels are considered "ground truth" for validation
- The model should match bootstrap labels with high accuracy (>90%)
- Edge cases help identify potential model issues

