import os
from collections import defaultdict
from utils import read_json, write_json, norm_text, has_any_keyword

ROOT = os.path.dirname(os.path.dirname(__file__))
RAW_PATH = os.path.join(ROOT, "data", "raw", "exercises_raw.json")
OUT_PATH = os.path.join(ROOT, "data", "curated", "exercises_curated.json")
RULES_PATH = os.path.join(ROOT, "config", "filter_rules.json")


def classify_bucket(exo: dict) -> str:
    body_part = norm_text(exo.get("bodyPart", ""))
    target = norm_text(exo.get("target", ""))
    name = norm_text(exo.get("name", ""))

    # core
    if body_part == "waist" or target in ("abs", "core") or any(k in name for k in ["plank", "crunch", "sit up", "dead bug"]):
        return "core"

    # cardio
    if body_part == "cardio" or any(k in name for k in ["burpee", "jumping", "mountain climber", "run", "sprint", "high knees"]):
        return "cardio"

    # upper
    if body_part in ("chest", "back", "shoulders", "upper arms", "lower arms"):
        return "upper"

    # lower
    if body_part in ("upper legs", "lower legs", "hips"):
        return "lower"

    # fallback
    if any(k in target for k in ["quads", "glutes", "hamstrings", "calves", "adductors"]):
        return "lower"
    return "upper"


def main():
    rules = read_json(RULES_PATH)
    raw = read_json(RAW_PATH)

    allowed_eq = set(norm_text(x) for x in rules["allowed_equipment"])
    exclude_kw = rules["exclude_name_keywords"]

    # 1) nettoyer + filtrer equipment + exclure keywords
    cleaned = []
    for exo in raw:
        name = norm_text(exo.get("name", ""))
        equipment = norm_text(exo.get("equipment", ""))
        body_part = norm_text(exo.get("bodyPart", ""))
        target = norm_text(exo.get("target", ""))

        if allowed_eq and equipment not in allowed_eq:
            continue
        if has_any_keyword(name, exclude_kw):
            continue

        exo2 = dict(exo)
        exo2["name"] = name
        exo2["equipment"] = equipment
        exo2["bodyPart"] = body_part
        exo2["target"] = target
        cleaned.append(exo2)

    # 2) dédup (name+equipment)
    dedupe_set = set()
    deduped = []
    for exo in cleaned:
        key = (exo.get("name", ""), exo.get("equipment", ""))
        if key in dedupe_set:
            continue
        dedupe_set.add(key)
        deduped.append(exo)

    # 3) limiter redondance (max per target, max per target+equipment)
    max_per_target = int(rules["max_per_target"])
    max_per_te = int(rules["max_per_target_equipment"])
    count_target = defaultdict(int)
    count_te = defaultdict(int)

    # priorité équipement (bodyweight/dumbbell etc.)
    eq_priority = {norm_text(eq): i for i, eq in enumerate(rules["priority_equipment_order"])}

    def relevance_score(exo: dict) -> int:
        eq = exo.get("equipment", "")
        # plus la priorité est faible, plus c'est important => score inverse
        return 1000 - eq_priority.get(eq, 999)

    picked = []
    for exo in sorted(deduped, key=relevance_score, reverse=True):
        t = exo.get("target", "")
        e = exo.get("equipment", "")
        if count_target[t] >= max_per_target:
            continue
        if count_te[(t, e)] >= max_per_te:
            continue
        picked.append(exo)
        count_target[t] += 1
        count_te[(t, e)] += 1

    # 4) appliquer quotas par bucket (upper/lower/core/cardio)
    quotas = rules["quotas"]
    bucketed = defaultdict(list)
    for exo in picked:
        bucketed[classify_bucket(exo)].append(exo)

    final = []
    for b in ["core", "cardio", "upper", "lower"]:
        final.extend(bucketed[b][: int(quotas[b])])

    # 5) limiter total 200–300
    tmin = int(rules["target_total_min"])
    tmax = int(rules["target_total_max"])

    if len(final) > tmax:
        final = final[:tmax]

    if len(final) < tmin:
        already = set((x["name"], x["equipment"]) for x in final)
        for exo in picked:
            k = (exo["name"], exo["equipment"])
            if k in already:
                continue
            final.append(exo)
            already.add(k)
            if len(final) >= tmin:
                break

    # output
    write_json(OUT_PATH, final)
    print(f"✅ Curated: {len(final)} exercices -> {OUT_PATH}")


if __name__ == "__main__":
    main()
