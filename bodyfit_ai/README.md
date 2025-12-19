# 🏋️ BodyFit AI - Analyse de Morphologie

Application d'analyse de morphologie corporelle utilisant MediaPipe et l'apprentissage automatique.

## 🚀 Installation

### 1. Créer un environnement virtuel

```powershell
# Créer l'environnement
python -m venv venv

# Activer l'environnement (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# OU pour CMD
.\venv\Scripts\activate.bat
```

### 2. Installer les dépendances

```powershell
pip install -r requirements.txt
```

## 📸 Utilisation

### Test de MediaPipe (simple)

```powershell
python test_mediapipe.py
```

### Extraction complète de mesures

```powershell
python extract_measurements.py person2.jpg --height 175
```

**Paramètres :**
- `person2.jpg` : chemin vers votre image
- `--height 175` : votre taille réelle en centimètres
- `--no-guidance` (optionnel) : désactive la validation de position

### Exemple de sortie

```json
{
    "measurements_cm": {
        "ShoulderWidth": 45.32,
        "Hips": 38.21,
        "Waist": 37.59,
        "ArmLength": 68.45,
        "LegLength": 92.18
    },
    "scale_cm_per_px": 0.12345,
    "ratio_shoulder_hips": 1.19,
    "morphology": "V-Shape"
}
```

## 📁 Structure du Projet

```
bodyfit_ai/
├── extract_measurements.py  # Script principal d'extraction
├── guidance.py              # Validation de position
├── test_mediapipe.py        # Test simple de MediaPipe
├── models/
│   ├── morphology_classifier/
│   │   ├── train.py         # Entraînement du modèle
│   │   ├── predict.py       # Prédiction de morphologie
│   │   └── features_utils.py
│   └── ...
├── person*.jpg/png          # Images de test
└── requirements.txt         # Dépendances Python
```

## ⚙️ Fonctionnalités

### ✅ Guidage Automatique
Le système valide automatiquement :
- 👤 Tête visible
- 🦶 Pieds visibles
- 🎯 Corps centré dans l'image
- 📏 Distance correcte de la caméra
- 🧍 Posture correcte (épaules horizontales)

### 📊 Mesures Extraites
- Largeur d'épaules
- Largeur de hanches
- Tour de taille (approximé)
- Longueur de bras
- Longueur de jambes

### 🤖 Classification de Morphologie
Le modèle ML classifie automatiquement votre morphologie.

## 🔧 Désactiver le Guidage

```powershell
python extract_measurements.py person2.jpg --height 175 --no-guidance
```

## 🐛 Dépannage

### Erreur "Aucun corps détecté"
- Assurez-vous que la personne est bien visible
- Vérifiez l'éclairage de l'image
- La personne doit être de face, corps entier visible

### Erreur "Photo refusée (guidage non respecté)"
- Centrez-vous dans l'image
- Reculez ou avancez pour avoir le bon cadrage
- Tenez-vous droit avec les épaules horizontales

## 📝 Notes

- Les mesures sont des approximations basées sur la détection de points clés
- Pour de meilleurs résultats, utilisez une photo de bonne qualité
- Portez des vêtements ajustés pour une meilleure détection
