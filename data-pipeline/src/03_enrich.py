import os
from utils import read_json, write_json, norm_text

ROOT = os.path.dirname(os.path.dirname(__file__))
IN_PATH = os.path.join(ROOT, "data", "curated", "exercises_curated.json")
OUT_PATH = os.path.join(ROOT, "data", "enriched", "exercises.json")

DEFAULTS_PATH = os.path.join(ROOT, "config", "defaults.json")
RULES_PATH = os.path.join(ROOT, "config", "enrichment_rules.json")

LEVEL_ENUM = ["beginner", "intermediate", "advanced"]


def apply_keyword_rules(text: str, rules_list, default=None):
    for rule in rules_list:
        keys = [norm_text(k) for k in rule.get("if_any", [])]
        if any(k in text for k in keys):
            return rule.get("set", default)
    return default


def difficulty_score(text: str, score_rules) -> int:
    s = 0
    for rule in score_rules:
        keys = [norm_text(k) for k in rule.get("if_any", [])]
        if any(k in text for k in keys):
            s += int(rule.get("add", 0))
    return s


def score_to_level(score: int) -> str:
    if score <= 1:
        return "beginner"
    if score <= 3:
        return "intermediate"
    return "advanced"


def pick_type(movement_pattern: str) -> str:
    if movement_pattern == "core":
        return "core"
    if movement_pattern == "cardio_conditioning":
        return "cardio"
    return "strength"


def goal_tags_from_type(exo_type: str, movement_pattern: str):
    if exo_type == "cardio":
        return ["fat_loss", "conditioning"]
    if exo_type == "core":
        return ["core_strength", "posture"]
    # strength
    if movement_pattern in ("squat", "hinge", "lunge", "push_horizontal", "push_vertical", "pull_horizontal", "pull_vertical"):
        return ["hypertrophy", "strength"]
    return ["general_fitness"]


def apply_joint_load(movement_pattern: str, joint_rules, defaults_joint):
    for rule in joint_rules:
        if movement_pattern in rule.get("pattern_in", []):
            return rule.get("set", defaults_joint)
    return defaults_joint


def contraindications_from_load(impact: str, joint_load: dict):
    knee = (joint_load.get("knee") == "high") or (impact == "high")
    back = joint_load.get("back") == "high"
    shoulder = joint_load.get("shoulder") == "high"
    return {"knee": bool(knee), "back": bool(back), "shoulder": bool(shoulder)}


def intensity_profile(defaults: dict, exo_type: str, goal_tags: list):
    templates = defaults["intensity_templates"]
    # priorité: strength/hypertrophy/cardio/core
    if "strength" in goal_tags:
        return templates["strength"]
    if "hypertrophy" in goal_tags:
        return templates["hypertrophy"]
    if exo_type == "cardio":
        return templates["cardio"]
    if exo_type == "core":
        return templates["endurance"]
    return templates["hypertrophy"]


def main():
    defaults = read_json(DEFAULTS_PATH)
    rules = read_json(RULES_PATH)
    curated = read_json(IN_PATH)

    kp = rules["keyword_rules"]["movement_pattern"]
    ki = rules["keyword_rules"]["impact"]
    kd = rules["keyword_rules"]["difficulty_score"]
    fallback = rules["bodypart_fallback_pattern"]
    joint_rules = rules["joint_load_rules"]

    enriched = []
    for exo in curated:
        name = norm_text(exo.get("name", ""))
        body_part = norm_text(exo.get("bodyPart", ""))
        equipment = norm_text(exo.get("equipment", ""))
        target = norm_text(exo.get("target", ""))

        # movement pattern
        movement = apply_keyword_rules(name, kp, default=None)
        if not movement:
            movement = fallback.get(body_part, defaults["movement_pattern"])

        # impact
        impact = apply_keyword_rules(name, ki, default=defaults["impact"])

        # level
        dscore = difficulty_score(name + " " + equipment, kd)
        level_min = score_to_level(dscore)

        # type + tags
        exo_type = pick_type(movement)
        goal_tags = goal_tags_from_type(exo_type, movement)

        # loads + contraindications
        joint_load = apply_joint_load(movement, joint_rules, defaults["joint_load"])
        contraindications = contraindications_from_load(impact, joint_load)

        # intensity
        intensity = intensity_profile(defaults, exo_type, goal_tags)

        # id stable
        src_id = exo.get("id", None)
        if src_id is None or str(src_id).strip() == "":
            exo_id = f"exdb_{name.replace(' ', '_')}_{equipment}"
        else:
            exo_id = f"exdb_{str(src_id).strip()}"

        enriched.append({
            "id": exo_id,
            "name": name,
            "source": {
                "provider": "ExerciseDB",
                "source_id": src_id,
                "gifUrl": exo.get("gifUrl", None)
            },
            "bodyPart": body_part,
            "target": target,
            "equipment": equipment,

            "type": exo_type,
            "goal_tags": goal_tags,
            "movement_pattern": movement,

            "impact": impact,
            "joint_load": joint_load,
            "contraindications": contraindications,

            "level_min": level_min,
            "level_max": "advanced",

            "intensity_profile": intensity
        })

    out = {
        "version": "1.0",
        "description": "Curated + enriched exercise dataset (offline) for rules+scoring recommendation",
        "exercises": enriched
    }

    write_json(OUT_PATH, out)
    print(f"✅ Enriched: {len(enriched)} exercices -> {OUT_PATH}")


if __name__ == "__main__":
    main()
