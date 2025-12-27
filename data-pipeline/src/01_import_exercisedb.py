import json
import os
import time
from datetime import datetime
import requests

ROOT = os.path.dirname(os.path.dirname(__file__))
CONFIG_PATH = os.path.join(ROOT, "config", "exercisedb_import.json")
OUT_RAW = os.path.join(ROOT, "data", "raw", "exercises_raw.json")
OUT_META = os.path.join(ROOT, "data", "raw", "import_meta.json")


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def ensure_dirs():
    os.makedirs(os.path.dirname(OUT_RAW), exist_ok=True)


def fetch_page(base_url, endpoint, headers, offset, limit):
    url = f"{base_url}{endpoint}"
    params = {"offset": offset, "limit": limit}
    r = requests.get(url, headers=headers, params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def main():
    cfg = load_config()
    ensure_dirs()

    base_url = cfg["base_url"]
    exercises_ep = cfg["endpoints"]["exercises"]

    # ✅ KEY UNIQUEMENT VIA ENV VAR
    key_env = cfg["rapidapi"].get("key_env", "RAPIDAPI_KEY")
    api_key = os.getenv(key_env)
    api_host = cfg["rapidapi"]["host"]

    if not api_key:
        raise SystemExit(
            f"❌ Variable d’environnement {key_env} non définie.\n"
            f"➡ PowerShell: $env:{key_env}=\"TA_CLE_RAPIDAPI\""
        )

    headers = {
        "X-RapidAPI-Key": api_key,
        "X-RapidAPI-Host": api_host
    }

    limit = int(cfg["pagination"]["limit"])
    offset = int(cfg["pagination"]["start_offset"])
    max_pages = int(cfg["pagination"]["max_pages"])
    throttle = int(cfg.get("throttle_ms", 0)) / 1000.0

    all_items = []
    page = 0

    print("▶ Import one-shot depuis ExerciseDB…")
    while page < max_pages:
        data = fetch_page(base_url, exercises_ep, headers, offset=offset, limit=limit)

        if not isinstance(data, list):
            print("⚠ Réponse inattendue. Stop.")
            break

        if len(data) == 0:
            print("✅ Fin: plus de résultats.")
            break

        all_items.extend(data)
        page += 1
        offset += limit

        if page % 10 == 0:
            print(f"… pages={page} | total={len(all_items)}")

        if throttle > 0:
            time.sleep(throttle)

    with open(OUT_RAW, "w", encoding="utf-8") as f:
        json.dump(all_items, f, ensure_ascii=False, indent=2)

    meta = {
        "imported_at": datetime.utcnow().isoformat() + "Z",
        "provider": cfg.get("provider"),
        "count": len(all_items)
    }
    with open(OUT_META, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    print(f"✅ OK: {len(all_items)} exercices importés")


if __name__ == "__main__":
    main()
