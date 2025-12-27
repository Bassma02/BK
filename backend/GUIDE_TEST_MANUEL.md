# 🧪 Guide de Test Manuel - BodyFit AI Backend

Guide complet pour tester manuellement tous les endpoints du backend.

---

## 📋 Prérequis

1. **Serveur démarré** :
   ```bash
   cd backend
   .\venv311\Scripts\activate
   uvicorn app.main:app --reload
   ```

2. **Image de test** : Ayez une photo de personne (de face, en tenue ajustée) prête
   - Format : JPEG ou PNG
   - Taille : < 10MB
   - Exemple : `../bodyfit_ai/person4.png` ou toute autre image

---

## 🌐 Méthode 1 : Swagger UI (RECOMMANDÉ - Le Plus Simple)

### Accéder à Swagger UI

1. **Démarrer le serveur** (voir prérequis)
2. **Ouvrir dans le navigateur** :
   ```
   http://localhost:8000/docs
   ```

3. **Tester directement** :
   - Cliquez sur un endpoint
   - Cliquez sur "Try it out"
   - Remplissez les champs
   - Cliquez sur "Execute"
   - Voir la réponse

### Endpoints à Tester dans Swagger

#### 1. Health Check
- **GET** `/api/v1/health`
- Aucun paramètre
- **Attendu** : `{"status": "healthy"}`

#### 2. Morphology Health
- **GET** `/api/v1/morphology/health`
- Aucun paramètre
- **Attendu** : Informations sur le modèle ML (chargé, classes, features)

#### 3. Validation Photo
- **POST** `/api/v1/analysis/validate-photo`
- **Paramètres** :
  - `image` : Fichier image (cliquez "Choose File")
  - `height_cm` (optionnel) : Ex. `175.0`
- **Attendu** : `{"status": "ok"}` ou `{"status": "invalid_photo"}` avec raisons

#### 4. Analyse Complète
- **POST** `/api/v1/analysis/analyze`
- **Paramètres** :
  - `image` : Fichier image
  - `height_cm` : Ex. `175.0`
  - `weight_kg` : Ex. `70.0`
  - `age` (optionnel) : Ex. `30`
  - `gender` (optionnel) : `"male"` ou `"female"`
  - `goal` (optionnel) : `"weight_loss"`, `"muscle_gain"`, etc.
  - `save` (optionnel) : `true` ou `false`
  - `profile_id` (optionnel) : UUID si `save=true`
- **Attendu** : Morphologie, mesures, BMI, insights

#### 5. Liste Exercices
- **GET** `/api/v1/exercises`
- **Query params** (optionnels) :
  - `limit` : Ex. `10`
  - `offset` : Ex. `0`
  - `type` : `"strength"`, `"cardio"`, `"core"`, etc.
  - `target` : `"abs"`, `"quads"`, etc.
  - `equipment` : `"body weight"`, `"dumbbells"`, etc.
- **Attendu** : Liste d'exercices avec pagination

#### 6. Détail Exercice
- **GET** `/api/v1/exercises/{exercise_id}`
- **Path param** : `exercise_id` (ex. `"exdb_0001"`)
- **Attendu** : Détails complets de l'exercice

#### 7. Recommandations (GET)
- **GET** `/api/v1/recommendations`
- **Query params** :
  - `morphology` : `"V"`, `"A"`, `"H"`, `"X"`, `"O"`
  - `goal` : `"weight_loss"`, `"muscle_gain"`, etc.
  - `equipment` (optionnel) : `"body weight"`, etc.
  - `fitness_level` (optionnel) : `"beginner"`, `"intermediate"`, `"advanced"`
  - `limit` (optionnel) : Ex. `10`
- **Attendu** : Liste d'exercices recommandés avec scores

#### 8. Recommandations (POST)
- **POST** `/api/v1/recommendations/generate`
- **Body JSON** :
  ```json
  {
    "morphology": "V",
    "goal": "weight_loss",
    "equipment": "body weight",
    "fitness_level": "intermediate",
    "limit": 10
  }
  ```
- **Attendu** : Recommandations avec résumé

#### 9. Strategy
- **POST** `/api/v1/programs/strategy`
- **Body JSON** :
  ```json
  {
    "profile": {
      "sex": "male",
      "age": 30,
      "height_cm": 175.0,
      "weight_kg": 70.0,
      "fitness_level": "intermediate",
      "main_goal": "fat_loss",
      "injuries": [],
      "availability": {
        "sessions_per_week": 4,
        "minutes_per_session": 45
      },
      "equipment_available": "body weight"
    },
    "morphology": {
      "type": "V",
      "confidence": "high",
      "confidence_numeric": 0.95
    },
    "bmi_info": {
      "bmi": 22.9,
      "category": "normal"
    }
  }
  ```
- **Attendu** : Stratégie d'entraînement avec focus distribution

#### 10. Génération Programme
- **POST** `/api/v1/programs/generate`
- **Body JSON** : Même structure que Strategy
- **Query params** (optionnels) :
  - `save` : `true` ou `false`
  - `profile_id` : UUID si `save=true`
- **Attendu** : Programme hebdomadaire complet (sessions, exercices)

#### 11. Profiles (CRUD)
- **POST** `/api/v1/profiles` - Créer profil
- **GET** `/api/v1/profiles/{profile_id}` - Obtenir profil
- **PUT** `/api/v1/profiles/{profile_id}` - Mettre à jour
- **GET** `/api/v1/profiles?limit=10&offset=0` - Lister

#### 12. Analyses Storage
- **POST** `/api/v1/analyses` - Sauvegarder analyse
- **GET** `/api/v1/analyses/{analysis_id}` - Obtenir analyse
- **GET** `/api/v1/analyses?profile_id=...&limit=10` - Lister

#### 13. Programmes Storage
- **POST** `/api/v1/programs` - Sauvegarder programme
- **GET** `/api/v1/programs/{program_id}` - Obtenir programme
- **GET** `/api/v1/programs?profile_id=...&limit=10` - Lister

#### 14. Workout Logs
- **POST** `/api/v1/workouts/logs` - Créer log
- **GET** `/api/v1/workouts/logs?profile_id=...&limit=10` - Lister
- **GET** `/api/v1/workouts/logs/stats?profile_id=...` - Statistiques

#### 15. Progress
- **POST** `/api/v1/progress` - Créer entrée
- **GET** `/api/v1/progress/history?profile_id=...&limit=10` - Historique
- **GET** `/api/v1/progress/stats?profile_id=...` - Statistiques

---

## 🔧 Méthode 2 : curl (Ligne de Commande)

### Prérequis
- Terminal PowerShell (Windows) ou Bash (Linux/Mac)
- Serveur démarré sur `http://localhost:8000`

### Exemples de Commandes curl

#### 1. Health Check
```powershell
curl http://localhost:8000/api/v1/health
```

#### 2. Morphology Health
```powershell
curl http://localhost:8000/api/v1/morphology/health
```

#### 3. Validation Photo
```powershell
curl -X POST "http://localhost:8000/api/v1/analysis/validate-photo" `
  -F "image=@../bodyfit_ai/person4.png" `
  -F "height_cm=175.0"
```

#### 4. Analyse Complète
```powershell
curl -X POST "http://localhost:8000/api/v1/analysis/analyze" `
  -F "image=@../bodyfit_ai/person4.png" `
  -F "height_cm=175.0" `
  -F "weight_kg=70.0" `
  -F "age=30" `
  -F "gender=male" `
  -F "goal=weight_loss"
```

#### 5. Liste Exercices
```powershell
curl "http://localhost:8000/api/v1/exercises?limit=5&type=strength"
```

#### 6. Recommandations (GET)
```powershell
curl "http://localhost:8000/api/v1/recommendations?morphology=V&goal=weight_loss&limit=5"
```

#### 7. Recommandations (POST)
```powershell
curl -X POST "http://localhost:8000/api/v1/recommendations/generate" `
  -H "Content-Type: application/json" `
  -d '{
    "morphology": "V",
    "goal": "weight_loss",
    "equipment": "body weight",
    "fitness_level": "intermediate",
    "limit": 10
  }'
```

#### 8. Strategy
```powershell
curl -X POST "http://localhost:8000/api/v1/programs/strategy" `
  -H "Content-Type: application/json" `
  -d '{
    "profile": {
      "sex": "male",
      "age": 30,
      "height_cm": 175.0,
      "weight_kg": 70.0,
      "fitness_level": "intermediate",
      "main_goal": "fat_loss",
      "injuries": [],
      "availability": {
        "sessions_per_week": 4,
        "minutes_per_session": 45
      },
      "equipment_available": "body weight"
    },
    "morphology": {
      "type": "V",
      "confidence": "high",
      "confidence_numeric": 0.95
    },
    "bmi_info": {
      "bmi": 22.9,
      "category": "normal"
    }
  }'
```

#### 9. Génération Programme
```powershell
curl -X POST "http://localhost:8000/api/v1/programs/generate" `
  -H "Content-Type: application/json" `
  -d '{
    "profile": {
      "sex": "male",
      "age": 30,
      "height_cm": 175.0,
      "weight_kg": 70.0,
      "fitness_level": "intermediate",
      "main_goal": "fat_loss",
      "injuries": [],
      "availability": {
        "sessions_per_week": 3,
        "minutes_per_session": 40
      },
      "equipment_available": "body weight"
    },
    "morphology": {
      "type": "V",
      "confidence": "high",
      "confidence_numeric": 0.95
    },
    "bmi_info": {
      "bmi": 22.9,
      "category": "normal"
    }
  }'
```

#### 10. Créer Profil
```powershell
curl -X POST "http://localhost:8000/api/v1/profiles" `
  -H "Content-Type: application/json" `
  -d '{
    "sex": "male",
    "age": 30,
    "height_cm": 175.0,
    "weight_kg": 70.0,
    "fitness_level": "intermediate",
    "main_goal": "fat_loss",
    "injuries": [],
    "availability": {
      "sessions_per_week": 4,
      "minutes_per_session": 45
    },
    "equipment_available": "body weight"
  }'
```

**Note** : Sauvegardez le `profile_id` retourné pour les tests suivants.

#### 11. Obtenir Profil
```powershell
curl "http://localhost:8000/api/v1/profiles/{profile_id}"
```

#### 12. Sauvegarder Analyse
```powershell
curl -X POST "http://localhost:8000/api/v1/analyses" `
  -H "Content-Type: application/json" `
  -d '{
    "profile_id": "{profile_id}",
    "photo_validation_status": "ok",
    "measurements_cm": {
      "shoulder_width": 45.0,
      "hips": 38.0,
      "waist": 30.0
    },
    "ratios": {
      "shoulder_to_hip_ratio": 1.18
    },
    "morphology": {
      "type": "V",
      "confidence": "high",
      "confidence_numeric": 0.95
    },
    "bmi_info": {
      "bmi": 22.9,
      "category": "normal"
    }
  }'
```

---

## 📱 Méthode 3 : Postman (Interface Graphique)

### Configuration

1. **Importer la collection** (optionnel) :
   - Créer une nouvelle collection "BodyFit AI"
   - Ajouter les requêtes une par une

2. **Variables d'environnement** :
   - `base_url` : `http://localhost:8000`
   - `profile_id` : (à remplir après création)
   - `analysis_id` : (à remplir après création)
   - `program_id` : (à remplir après création)

### Requêtes à Créer

1. **Health Check** - GET `{{base_url}}/api/v1/health`
2. **Morphology Health** - GET `{{base_url}}/api/v1/morphology/health`
3. **Validate Photo** - POST `{{base_url}}/api/v1/analysis/validate-photo` (Body: form-data)
4. **Analyze** - POST `{{base_url}}/api/v1/analysis/analyze` (Body: form-data)
5. **List Exercises** - GET `{{base_url}}/api/v1/exercises?limit=10`
6. **Get Exercise** - GET `{{base_url}}/api/v1/exercises/exdb_0001`
7. **Get Recommendations** - GET `{{base_url}}/api/v1/recommendations?morphology=V&goal=weight_loss`
8. **Generate Recommendations** - POST `{{base_url}}/api/v1/recommendations/generate` (Body: JSON)
9. **Compute Strategy** - POST `{{base_url}}/api/v1/programs/strategy` (Body: JSON)
10. **Generate Program** - POST `{{base_url}}/api/v1/programs/generate` (Body: JSON)
11. **Create Profile** - POST `{{base_url}}/api/v1/profiles` (Body: JSON)
12. **Get Profile** - GET `{{base_url}}/api/v1/profiles/{{profile_id}}`
13. **Save Analysis** - POST `{{base_url}}/api/v1/analyses` (Body: JSON)
14. **Get Analysis** - GET `{{base_url}}/api/v1/analyses/{{analysis_id}}`
15. **Save Program** - POST `{{base_url}}/api/v1/programs` (Body: JSON)
16. **Get Program** - GET `{{base_url}}/api/v1/programs/{{program_id}}`
17. **Create Workout Log** - POST `{{base_url}}/api/v1/workouts/logs` (Body: JSON)
18. **Get Workout Stats** - GET `{{base_url}}/api/v1/workouts/logs/stats?profile_id={{profile_id}}`
19. **Create Progress Entry** - POST `{{base_url}}/api/v1/progress` (Body: JSON)
20. **Get Progress Stats** - GET `{{base_url}}/api/v1/progress/stats?profile_id={{profile_id}}`

---

## 🔄 Workflow Complet de Test

### Scénario 1 : Analyse → Recommandations

1. **Valider photo** :
   ```
   POST /api/v1/analysis/validate-photo
   → Vérifier status: "ok"
   ```

2. **Analyser photo** :
   ```
   POST /api/v1/analysis/analyze
   → Récupérer morphology.type (ex: "V")
   ```

3. **Obtenir recommandations** :
   ```
   GET /api/v1/recommendations?morphology=V&goal=weight_loss
   → Vérifier liste d'exercices avec scores
   ```

### Scénario 2 : Analyse → Programme Complet

1. **Créer profil** :
   ```
   POST /api/v1/profiles
   → Sauvegarder profile_id
   ```

2. **Analyser photo (avec save)** :
   ```
   POST /api/v1/analysis/analyze?save=true&profile_id={profile_id}
   → Récupérer analysis_id et morphology
   ```

3. **Générer programme** :
   ```
   POST /api/v1/programs/generate?save=true&profile_id={profile_id}
   → Vérifier programme hebdomadaire (sessions, exercices)
   ```

4. **Logger une session** :
   ```
   POST /api/v1/workouts/logs
   Body: {
     "profile_id": "...",
     "program_id": "...",
     "session_date": "2025-12-27T10:00:00",
     "session_name": "Week1 Day1",
     "completed": true
   }
   ```

5. **Vérifier statistiques** :
   ```
   GET /api/v1/workouts/logs/stats?profile_id={profile_id}
   → Vérifier completion_rate, last_7_days, etc.
   ```

### Scénario 3 : Feedback & Régénération

1. **Soumettre feedback** :
   ```
   POST /api/v1/programs/{program_id}/feedback
   Body: {
     "difficulty": "too_hard",
     "pain": ["knees"],
     "notes": "Exercices trop difficiles"
   }
   ```

2. **Régénérer programme** :
   ```
   POST /api/v1/programs/{program_id}/regenerate?save=true
   → Vérifier nouveau programme (intensity réduite, impact réduit)
   ```

---

## ✅ Checklist de Vérification

### Endpoints Critiques
- [ ] `GET /api/v1/health` → Status 200
- [ ] `GET /api/v1/morphology/health` → Model loaded: true
- [ ] `POST /api/v1/analysis/validate-photo` → Status "ok" ou "invalid_photo"
- [ ] `POST /api/v1/analysis/analyze` → Morphology + measurements + BMI
- [ ] `GET /api/v1/exercises` → Liste d'exercices
- [ ] `GET /api/v1/recommendations` → Exercices recommandés
- [ ] `POST /api/v1/programs/generate` → Programme hebdomadaire

### Fonctionnalités Storage
- [ ] Créer profil → Retourne profile_id
- [ ] Obtenir profil → Retourne données correctes
- [ ] Sauvegarder analyse → Retourne analysis_id
- [ ] Sauvegarder programme → Retourne program_id
- [ ] Logger workout → Retourne log_id
- [ ] Statistiques workout → Retourne completion_rate

### Validations
- [ ] Photo invalide → Rejet avec raisons
- [ ] Mesures manquantes → Erreur claire
- [ ] Profil inexistant → 404
- [ ] Paramètres invalides → 422 (validation error)

---

## 🐛 Dépannage

### Erreur : "Connection refused"
- **Solution** : Vérifier que le serveur est démarré (`uvicorn app.main:app --reload`)

### Erreur : "Model not loaded"
- **Solution** : Vérifier que `bodyfit_ai/models/morphology_ml/artifacts/rf_morphology.pkl` existe

### Erreur : "Photo invalide"
- **Solution** : Utiliser une photo de face, bien éclairée, avec personne entièrement visible

### Erreur : "422 Validation Error"
- **Solution** : Vérifier les types de données (ex: `height_cm` doit être un nombre, pas une chaîne)

### Erreur : "404 Not Found"
- **Solution** : Vérifier que l'ID existe (profile_id, analysis_id, etc.)

---

## 📊 Vérification des Réponses

### Analyse Réussie
```json
{
  "morphology": {
    "type": "V",
    "confidence": "high",
    "confidence_numeric": 0.95,
    "probabilities": {
      "V": 0.95,
      "A": 0.02,
      ...
    }
  },
  "measurements_cm": {
    "shoulder_width": 45.0,
    "hips": 38.0,
    ...
  },
  "body_composition": {
    "bmi": 22.9,
    "category": "normal"
  }
}
```

### Programme Généré
```json
{
  "strategy_summary": {
    "strategy_type": "fat_loss",
    "intensity_level": "moderate",
    "focus_distribution": {
      "cardio_pct": 40.0,
      "upper_body_pct": 10.0,
      ...
    }
  },
  "program": {
    "sessions_per_week": 3,
    "week_plan": [
      {
        "session_name": "Day 1",
        "session_type": "FULL_BODY",
        "warm_up": [...],
        "main_workout": [...],
        "cool_down": [...]
      }
    ]
  }
}
```

---

## 💡 Conseils

1. **Commencer simple** : Tester d'abord les endpoints GET (health, exercises)
2. **Utiliser Swagger UI** : C'est le plus simple pour tester rapidement
3. **Sauvegarder les IDs** : Notez les `profile_id`, `analysis_id`, etc. pour les tests suivants
4. **Tester les erreurs** : Essayez des valeurs invalides pour vérifier la validation
5. **Workflow complet** : Testez un scénario end-to-end (analyse → programme → logs)

---

**Bon test ! 🚀**

