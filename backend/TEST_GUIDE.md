# 🧪 Guide de Test - Backend BodyFit AI

## Prérequis

1. **Serveur démarré** :
   ```powershell
   cd backend
   uvicorn app.main:app --reload
   ```

2. **Vérifier que le serveur tourne** :
   - Ouvrir : http://localhost:8000
   - Vous devriez voir : `{"message": "BodyFit AI API", ...}`

---

## Méthode 1 : Swagger UI (Recommandé) ⭐

### Étapes

1. **Ouvrir Swagger** :
   ```
   http://localhost:8000/docs
   ```

2. **Trouver l'endpoint** :
   - Chercher `POST /api/v1/analysis`
   - Cliquer dessus pour voir les détails

3. **Cliquer "Try it out"**

4. **Remplir les champs** :
   - **image** : Cliquer "Choose File" et sélectionner une image
     - Formats acceptés : JPEG, PNG
     - Taille max : 10MB
     - Exemple : Utiliser `../bodyfit_ai/person2.jpg` si disponible
   
   - **height_cm** : `175.0` (taille en cm)
   - **weight_kg** : `70.0` (poids en kg)
   - **age** : `30` (optionnel)
   - **gender** : `male` ou `female` (optionnel)
   - **goal** : `weight_loss` (optionnel)
     - Options : `weight_loss`, `muscle_gain`, `maintenance`, `endurance`
   - **enable_guidance** : `true` (optionnel, défaut: true)

5. **Cliquer "Execute"**

6. **Vérifier la réponse** :
   - Code : `200 OK`
   - Response body devrait contenir :
     ```json
     {
       "measurements_cm": {
         "shoulder_width": 45.32,
         "hips": 38.21,
         ...
       },
       "morphology": {
         "type": "V",
         "confidence": "high",
         ...
       },
       "body_composition": {
         "bmi": 23.5,
         "category": "normal",
         ...
       },
       "insights": {
         "summary": "...",
         "recommendations": [...]
       }
     }
     ```

---

## Méthode 2 : curl (PowerShell)

### Commande de base

```powershell
# Depuis le dossier bodyfit_ai (où sont les images de test)
cd ..\bodyfit_ai

curl -X POST "http://localhost:8000/api/v1/analysis" `
  -F "image=@person2.jpg" `
  -F "height_cm=175" `
  -F "weight_kg=70" `
  -F "goal=weight_loss"
```

### Avec tous les paramètres

```powershell
curl -X POST "http://localhost:8000/api/v1/analysis" `
  -F "image=@person2.jpg" `
  -F "height_cm=175" `
  -F "weight_kg=70" `
  -F "age=30" `
  -F "gender=male" `
  -F "goal=weight_loss" `
  -F "enable_guidance=true"
```

---

## Méthode 3 : Python Script

### Créer un fichier `test_api.py` dans `backend/`

```python
import requests

url = "http://localhost:8000/api/v1/analysis"

# Chemin vers une image de test
image_path = "../bodyfit_ai/person2.jpg"

# Préparer les données
with open(image_path, "rb") as f:
    files = {"image": f}
    data = {
        "height_cm": 175.0,
        "weight_kg": 70.0,
        "age": 30,
        "gender": "male",
        "goal": "weight_loss",
        "enable_guidance": True
    }
    
    # Envoyer la requête
    response = requests.post(url, files=files, data=data)
    
    # Afficher le résultat
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
```

### Exécuter

```powershell
cd backend
python test_api.py
```

---

## Méthode 4 : Test avec Postman

1. **Créer une nouvelle requête POST**
   - URL : `http://localhost:8000/api/v1/analysis`

2. **Body** : Sélectionner `form-data`

3. **Ajouter les champs** :
   - `image` : Type `File`, sélectionner une image
   - `height_cm` : Type `Text`, valeur `175`
   - `weight_kg` : Type `Text`, valeur `70`
   - `goal` : Type `Text`, valeur `weight_loss`

4. **Envoyer la requête**

---

## ✅ Vérifications de Base

### Test 1 : Health Check
```powershell
curl http://localhost:8000/api/v1/health
```
**Attendu** : `{"status": "healthy", "version": "1.0.0"}`

### Test 2 : Root Endpoint
```powershell
curl http://localhost:8000/
```
**Attendu** : `{"message": "BodyFit AI API", ...}`

### Test 3 : Documentation
- Ouvrir : http://localhost:8000/docs
- **Attendu** : Interface Swagger avec tous les endpoints

---

## ⚠️ Erreurs Courantes

### Erreur 400 : "Type de fichier non supporté"
**Cause** : Format d'image non supporté
**Solution** : Utiliser JPEG ou PNG

### Erreur 400 : "Fichier trop volumineux"
**Cause** : Image > 10MB
**Solution** : Réduire la taille de l'image

### Erreur 400 : "Aucun corps détecté"
**Cause** : MediaPipe ne détecte pas de personne
**Solution** :
- Utiliser une image avec une personne bien visible
- Vérifier l'éclairage
- Essayer avec `enable_guidance=false`

### Erreur 400 : "Photo refusée (guidage non respecté)"
**Cause** : La pose ne respecte pas les critères
**Solution** :
- Utiliser `enable_guidance=false` pour tester
- Ou prendre une photo avec :
  - Personne centrée
  - Tête et pieds visibles
  - Posture droite

### Erreur 422 : "Données utilisateur invalides"
**Cause** : height_cm ou weight_kg invalides
**Solution** : Vérifier que les valeurs sont des nombres positifs

---

## 📸 Images de Test

Si vous avez des images dans `bodyfit_ai/` :
- `person.jpg`
- `person2.jpg`
- `person3.png`
- `person4.png`

Sinon, utilisez n'importe quelle photo avec une personne debout, bien visible.

---

## 🎯 Test Complet Recommandé

1. **Test minimal** :
   - Image + height_cm + weight_kg seulement
   - Vérifier que ça fonctionne

2. **Test complet** :
   - Tous les paramètres (age, gender, goal)
   - Vérifier que les insights sont personnalisés

3. **Test avec différents goals** :
   - `weight_loss`
   - `muscle_gain`
   - `maintenance`
   - Vérifier que les recommandations changent

4. **Test avec différents BMI** :
   - BMI normal (ex: height=175, weight=70)
   - BMI overweight (ex: height=175, weight=90)
   - Vérifier que la catégorie change

---

## 📊 Exemple de Réponse Attendue

```json
{
  "measurements_cm": {
    "shoulder_width": 45.32,
    "hips": 38.21,
    "waist": 37.59,
    "arm_length": 68.45,
    "leg_length": 92.18
  },
  "scale_cm_per_px": 0.12345,
  "morphology": {
    "type": "V",
    "confidence": "high",
    "ratios": {
      "shoulder_hip": 1.186,
      "waist_hip": 0.984,
      "shoulder_waist": 1.206,
      "arm_leg": 0.742
    }
  },
  "body_composition": {
    "bmi": 22.9,
    "category": "normal",
    "bmi_status": "Normal weight"
  },
  "insights": {
    "summary": "Your body type is V-shaped (inverted triangle) with normal BMI.",
    "recommendations": [
      "Focus on lower body exercises to balance proportions",
      "Maintain your current healthy lifestyle",
      "Combine cardio and strength training for optimal results"
    ]
  }
}
```

---

## 🚀 Quick Start

**Le plus rapide** :

1. Démarrer le serveur :
   ```powershell
   cd backend
   uvicorn app.main:app --reload
   ```

2. Ouvrir Swagger :
   ```
   http://localhost:8000/docs
   ```

3. Tester l'endpoint `POST /api/v1/analysis` avec une image

**C'est tout !** 🎉

