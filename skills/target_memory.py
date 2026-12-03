import json
from pathlib import Path

MEMORY_FILE = Path(__file__).resolve().parent.parent / "memory" / "last_target.json"

def save_last_target(text, x, y):
    MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    data = {"text": text, "x": int(x), "y": int(y)}
    MEMORY_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data

def get_last_target():
    try:
        data = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
        return data.get("text") or None
    except (OSError, ValueError, TypeError):
        return None
