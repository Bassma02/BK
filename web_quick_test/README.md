# 🧪 Quick Test Page - BodyFit AI Backend

Page de test HTML statique minimale pour tester rapidement le backend FastAPI avant l'intégration Flutter.

## 🚨 IMPORTANT : Résoudre les erreurs CORS

Si vous voyez des erreurs CORS (`Access-Control-Allow-Origin`), vous avez **2 options** :

### ✅ Solution 1 : Servir la page via HTTP (RECOMMANDÉ)

**Windows :**
```bash
# Option A : Utiliser le script Python
python serve.py

# Option B : Utiliser le fichier .bat
START_SERVER.bat
```

**Linux/Mac :**
```bash
python3 serve.py
```

Puis ouvrez : **http://localhost:8080**

**Alternative (sans Python) :**
```bash
# Node.js
npx http-server -p 8080

# PHP
php -S localhost:8080
```

### ✅ Solution 2 : Autoriser `null` dans le backend (DÉVELOPPEMENT UNIQUEMENT)

Le backend a déjà été configuré pour accepter `null` (origine `file://`). Si ça ne fonctionne pas, redémarrez le serveur backend :

```bash
cd backend
uvicorn app.main:app --reload
```

---

## 📁 Fichiers

- `index.html` - Structure HTML
- `app.js` - Logique JavaScript (fetch API)
- `styles.css` - Styles CSS minimalistes
- `serve.py` - Serveur HTTP simple (pour éviter CORS)

## 🚀 Utilisation

### 1. Démarrer le serveur backend

```bash
cd backend
.\venv311\Scripts\activate
uvicorn app.main:app --reload
```

### 2. Servir la page de test

**Option A : Via serve.py (recommandé)**
```bash
cd web_quick_test
python serve.py
```

**Option B : Via serveur HTTP simple**
```bash
# Python
python -m http.server 8080

# Node.js
npx http-server -p 8080
```

### 3. Ouvrir dans le navigateur

Ouvrez : **http://localhost:8080**

### 4. Tester

1. **Check Health** : Cliquez pour vérifier que le backend répond
2. **Sélectionner une image** : Choisissez une photo de personne
3. **Validate Photo** : Teste l'endpoint de validation
4. **Analyze** : Teste l'endpoint d'analyse complète

## ⚙️ Configuration

Pour changer l'URL du backend, modifiez dans `app.js` :

```javascript
const BACKEND_URL = 'http://localhost:8000';
```

## 📋 Endpoints Testés

- `GET /api/v1/health` - Health check
- `POST /api/v1/analysis/validate-photo` - Validation photo (multipart/form-data)
- `POST /api/v1/analysis/analyze` - Analyse complète (multipart/form-data)

## 🎨 Fonctionnalités

- ✅ Affichage du statut HTTP
- ✅ Formatage JSON lisible
- ✅ États de chargement
- ✅ Gestion d'erreurs
- ✅ Validation fichier sélectionné
- ✅ Interface propre et responsive

## 🔧 Dépannage

### CORS Errors

**Problème** : `Access-Control-Allow-Origin` error

**Solutions** :
1. ✅ **Utiliser `serve.py`** (recommandé) - évite complètement le problème
2. ✅ Le backend accepte déjà `null` - redémarrez le serveur backend si nécessaire
3. ✅ Vérifiez que le backend tourne sur `http://localhost:8000`

### File Upload Errors

Assurez-vous que :
- Le fichier est une image (JPEG/PNG)
- La taille < 10MB
- Le serveur backend est démarré

### Connection Refused

Vérifiez que le serveur backend tourne sur `http://localhost:8000`

### Port Already in Use

Si le port 8080 est occupé, modifiez `PORT = 8080` dans `serve.py`
