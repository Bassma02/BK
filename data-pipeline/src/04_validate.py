import os
from utils import read_json

ROOT = os.path.dirname(os.path.dirname(__file__))
IN_PATH = os.path.join(ROOT, "data", "enriched", "exercises.json")

REQUIRED = [
    "id", "name", "bodyPart", "target", "equipment",
    "type", "goal_tags", "movement_pattern",
    "impact", "joint_load", "contraindications",
    "level_min", "level_max", "intensity_profile"
]

IMPACT_ENUM = {"low", "med", "high", "medium"}
LEVEL_ENUM = {"beginner", "intermediate", "advanced"}
LOAD_ENUM = {"low", "med", "medium", "high"}


def main():
    data = read_json(IN_PATH)
    exos = data.get("exercises", [])

    # IDs uniques
    seen = set()
    for e in exos:
        eid = e.get("id")
        if eid in seen:
            raise SystemExit(f"❌ ID dupliqué: {eid}")
        seen.add(eid)

    # Champs + cohérence
    for i, e in enumerate(exos):
        missing = [k for k in REQUIRED if k not in e]
        if missing:
            raise SystemExit(f"❌ Exo index {i} missing fields: {missing}")

        if e["impact"] not in IMPACT_ENUM:
            raise SystemExit(f"❌ impact invalide {e['impact']} pour {e['id']}")

        if e["level_min"] not in LEVEL_ENUM or e["level_max"] not in LEVEL_ENUM:
            raise SystemExit(f"❌ level invalide pour {e['id']}")

        jl = e["joint_load"]
        if any(jl.get(j) not in LOAD_ENUM for j in ["knee", "back", "shoulder"]):
            raise SystemExit(f"❌ joint_load invalide pour {e['id']}: {jl}")

        ci = e["contraindications"]
        if not isinstance(ci.get("knee"), bool) or not isinstance(ci.get("back"), bool) or not isinstance(ci.get("shoulder"), bool):
            raise SystemExit(f"❌ contraindications invalides (bool) pour {e['id']}: {ci}")

        # cohérence simple
        if jl.get("knee") == "high" and ci.get("knee") is False:
            raise SystemExit(f"❌ incohérence knee: {e['id']} (knee high mais ci.knee=false)")
        if jl.get("back") == "high" and ci.get("back") is False:
            raise SystemExit(f"❌ incohérence back: {e['id']} (back high mais ci.back=false)")
        if jl.get("shoulder") == "high" and ci.get("shoulder") is False:
            raise SystemExit(f"❌ incohérence shoulder: {e['id']} (shoulder high mais ci.shoulder=false)")

    print(f"✅ Validation OK: {len(exos)} exercices. Dataset propre.")


if __name__ == "__main__":
    main()
