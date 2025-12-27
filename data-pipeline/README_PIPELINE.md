# Data Pipeline – Workout Dataset (Offline)

Objectif :
- Produire `data/enriched/exercises.json` utilisable 100% offline
- Aucun appel API pendant la démo PFE

Pipeline :
1. Import one-shot ExerciseDB
2. Filtrage & curation (200–300 exercices)
3. Enrichissement via règles (rules + scoring)
4. Validation qualité

⚠️ Ce pipeline est indépendant de MediaPipe (hors scope).
