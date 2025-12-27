# BodyFit AI - Backend API

API REST pour l'analyse morphologique et recommandation de programmes d'entraînement.

## ⚠️ IMPORTANT : Configuration de l'Environnement

**Python 3.12 n'est PAS supporté par MediaPipe sur Windows.**

**Version Python requise : Python 3.11 (ou 3.10)**

Si vous rencontrez l'erreur `AttributeError: module 'mediapipe' has no attribute 'solutions'`, c'est que vous utilisez Python 3.12.

**Voir `SETUP_ENVIRONMENT.md` pour les instructions complètes de configuration.**

### Setup Rapide (Python 3.11)

```powershell
# 1. Supprimer venv existant
cd backend
Remove-Item -Recurse -Force venv

# 2. Créer nouveau venv avec Python 3.11
py -3.11 -m venv venv

# 3. Activer
.\venv\Scripts\Activate.ps1

# 4. Installer dépendances
python -m pip install --upgrade pip setuptools wheel
pip install -r requirements.txt

# 5. Vérification (OBLIGATOIRE)
python test_mediapipe_sanity.py
# Doit afficher : ✅ TOUS LES TESTS RÉUSSIS
```

---

## 🚀 Démarrage Rapide

### 1. Installation

```bash
# Créer environnement virtuel (avec Python 3.11)
py -3.11 -m venv venv

# Activer (Windows)
.\venv\Scripts\Activate.ps1

# Activer (Linux/Mac)
source venv/bin/activate

# Installer dépendances
pip install -r requirements.txt
```

### 2. Configuration

```bash
# Copier fichier .env.example vers .env
cp .env.example .env

# Modifier .env si nécessaire (chemins, etc.)
```

### 3. Lancer le serveur

```bash
# Mode développement (avec reload)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Mode production
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 4. Accéder à la documentation

- **Swagger UI** : http://localhost:8000/docs
- **ReDoc** : http://localhost:8000/redoc
- **Health Check** : http://localhost:8000/api/v1/health

## 📁 Structure

```
backend/
├── app/
│   ├── main.py              # Point d'entrée FastAPI
│   ├── api/v1/              # Routes API
│   ├── core/                # Configuration, logging
│   ├── services/            # Logique métier
│   ├── models/              # Schémas Pydantic
│   └── utils/               # Utilitaires
├── tests/                   # Tests
├── requirements.txt         # Dépendances
└── .env                     # Variables d'environnement
```

## 🔌 Endpoints Principaux

### Health Check
- `GET /api/v1/health` - Vérifier que l'API fonctionne

### Analyse Morphologique
- `POST /api/v1/analysis/analyze` - Analyser une photo

### Exercices
- `GET /api/v1/exercises` - Liste des exercices

## 🧪 Tests Rapides

### 1. Lancer le serveur

```bash
uvicorn app.main:app --reload
```

### 2. Tester les endpoints

- **Root** : http://localhost:8000/
- **Health** : http://localhost:8000/api/v1/health
- **Documentation** : http://localhost:8000/docs

### 3. Vérifier que tout fonctionne

✅ Le serveur démarre sans erreur  
✅ `/api/v1/health` retourne `{"status": "healthy"}`  
✅ `/docs` affiche la documentation Swagger  

**Pour un guide de test complet, voir `TESTING_GUIDE.md`**

---

## 📝 Notes

- Les modules `bodyfit_ai/` et `data-pipeline/` doivent être dans le même répertoire parent que `backend/`
- Les images uploadées sont stockées dans `./uploads/` (configurable via `.env`)

