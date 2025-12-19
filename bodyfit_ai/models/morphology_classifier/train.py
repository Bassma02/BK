# models/morphology_classifier/train.py

import os
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import joblib

from models.morphology_classifier.features_utils import classify_morphology

# Chemin vers le CSV (depuis ce fichier)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
csv_path = os.path.join(BASE_DIR, "..", "..", "Body Measurements _ original_CSV.csv")

# Normalisation du chemin
csv_path = os.path.normpath(csv_path)

print(f"Chargement du CSV depuis : {csv_path}")
df = pd.read_csv(csv_path)
# ✨ IMPORTANT : nettoyer les noms de colonnes
df.columns = df.columns.str.strip()       # enlève les espaces au début/fin
print("Colonnes du CSV :", df.columns)    # pour vérifier une seule fois


# Ajouter la colonne de morphologie à partir des mesures
df["morphology"] = df.apply(classify_morphology, axis=1)

# Features utilisées pour le modèle
FEATURES = ["ShoulderWidth", "Hips", "Waist", "ArmLength", "LegLength"]

X = df[FEATURES]
y = df["morphology"]

# Encodage des labels
le = LabelEncoder()
y_encoded = le.fit_transform(y)

# Split train / validation
X_train, X_val, y_train, y_val = train_test_split(
    X, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
)

# Modèle simple : RandomForest
clf = RandomForestClassifier(
    n_estimators=200,
    random_state=42
)

clf.fit(X_train, y_train)

# Évaluation
y_pred = clf.predict(X_val)
print("\n=== Rapport de classification ===")
print(classification_report(y_val, y_pred, target_names=le.classes_))

# Sauvegarde des artefacts dans le même dossier que ce script
model_path = os.path.join(BASE_DIR, "pipeline.joblib")
le_path = os.path.join(BASE_DIR, "label_encoder.joblib")

joblib.dump(clf, model_path)
joblib.dump(le, le_path)

print(f"\n✅ Modèle sauvegardé dans : {model_path}")
print(f"✅ Label encoder sauvegardé dans : {le_path}")
