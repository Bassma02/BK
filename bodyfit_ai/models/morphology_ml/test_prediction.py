"""Quick test script for morphology prediction."""
from predict_morphology import MorphologyPredictor

# Initialize predictor
predictor = MorphologyPredictor()

# Test case 1: V shape (wide shoulders, narrow hips)
print("=" * 60)
print("TEST 1: V Shape (Triangle Inverted)")
print("=" * 60)
result1 = predictor.predict({
    'ShoulderWidth': 45.0,  # cm
    'Waist': 30.0,
    'Hips': 38.0,
    'LegLength': 90.0,
    'TotalHeight': 175.0
})
print(f"Morphology: {result1['morphology']}")
print(f"Confidence: {result1['confidence']:.2%}")
print("Probabilities:")
for label, prob in sorted(result1['probabilities'].items()):
    print(f"  {label}: {prob:.2%}")

# Test case 2: A shape (narrow shoulders, wide hips)
print("\n" + "=" * 60)
print("TEST 2: A Shape (Triangle / Pear)")
print("=" * 60)
result2 = predictor.predict({
    'ShoulderWidth': 35.0,  # cm
    'Waist': 28.0,
    'Hips': 42.0,
    'LegLength': 85.0,
    'TotalHeight': 165.0
})
print(f"Morphology: {result2['morphology']}")
print(f"Confidence: {result2['confidence']:.2%}")
print("Probabilities:")
for label, prob in sorted(result2['probabilities'].items()):
    print(f"  {label}: {prob:.2%}")

# Test case 3: X shape (hourglass)
print("\n" + "=" * 60)
print("TEST 3: X Shape (Hourglass)")
print("=" * 60)
result3 = predictor.predict({
    'ShoulderWidth': 40.0,  # cm
    'Waist': 28.0,
    'Hips': 40.0,
    'LegLength': 88.0,
    'TotalHeight': 170.0
})
print(f"Morphology: {result3['morphology']}")
print(f"Confidence: {result3['confidence']:.2%}")
print("Probabilities:")
for label, prob in sorted(result3['probabilities'].items()):
    print(f"  {label}: {prob:.2%}")

print("\n" + "=" * 60)
print("[SUCCESS] All predictions completed!")
print("=" * 60)


