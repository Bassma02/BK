# 📸 Dossier d'Images de Test

Ce dossier contient des images de test pour valider le backend.

## 📋 Instructions

### Option 1 : Utiliser les images existantes

Si vous avez des images dans le dossier `bodyfit_ai/` :
- `person.jpg`
- `person2.jpg`
- `person3.png`
- `person4.png`

Vous pouvez les utiliser directement dans les tests.

### Option 2 : Ajouter vos propres images

Placez vos images de test dans ce dossier (`tests_samples/`) :
- Formats acceptés : `.jpg`, `.jpeg`, `.png`
- Taille recommandée : < 10MB
- Contenu : Photo d'une personne debout, bien visible

### Option 3 : Créer des images de test

**Images valides** :
- Personne debout, entièrement visible
- Tête et pieds visibles
- Bon éclairage
- Posture droite
- Centrée dans l'image

**Images invalides** (pour tester les erreurs) :
- Photo sans personne → `no_person_detected`
- Photo avec tête coupée → `missing_head`
- Photo avec jambes coupées → `missing_legs`
- Photo trop sombre → `too_dark`
- Photo trop proche → `too_close`

## 🧪 Utilisation dans les tests

### Avec Swagger
1. Ouvrir : http://localhost:8000/docs
2. Endpoint : `POST /api/v1/analysis/validate-photo`
3. Cliquer "Choose File" et sélectionner une image de ce dossier

### Avec le script Python
Modifier `IMAGE_PATH` dans `test_validation.py` :
```python
IMAGE_PATH = Path("tests_samples/your_image.jpg")
```

### Avec curl
```powershell
curl -X POST "http://localhost:8000/api/v1/analysis/validate-photo" `
  -F "image=@tests_samples/your_image.jpg"
```

## 📝 Notes

- Les images de ce dossier ne sont pas versionnées (ajoutées à `.gitignore`)
- Pour des tests de production, utilisez des images anonymisées
- Les images sont supprimées automatiquement après traitement (stockage temporaire)

