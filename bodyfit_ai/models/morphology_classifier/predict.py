# models/morphology_classifier/predict.py

import os
import joblib
import numpy as np

# Localisation du dossier courant (morphology_classifier)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Chemins vers le modèle et le label encoder
model_path = os.path.join(BASE_DIR, "pipeline.joblib")
le_path = os.path.join(BASE_DIR, "label_encoder.joblib")

# Chargement du modèle et de l'encodeur de labels
clf = joblib.load(model_path)
le = joblib.load(le_path)


def predict_from_measurements(shoulders, hips, waist, arm_length, leg_length):
    """
    Prédit la morphologie à partir des 5 mesures utilisées pour l'entraînement :
    ShoulderWidth, Hips, Waist, ArmLength, LegLength.

    Retourne une lettre parmi : 'A', 'V', 'X', 'H', 'O'.
    """
    X = np.array([[shoulders, hips, waist, arm_length, leg_length]], dtype=float)
    y_pred = clf.predict(X)
    label = le.inverse_transform(y_pred)[0]
    return label
