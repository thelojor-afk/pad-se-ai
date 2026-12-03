import json
from pathlib import Path
from datetime import datetime

MEMORY_FILE = Path(__file__).resolve().parent.parent / "memory" / "conversations.json"


def load_history():
    if not MEMORY_FILE.exists():
        return []

    try:
        with MEMORY_FILE.open("r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return []


def save_message(role, content):
    history = load_history()

    history.append({
        "role": role,
        "content": content,
        "time": datetime.now().isoformat(timespec="seconds")
    })

    history = history[-100:]

    MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)

    with MEMORY_FILE.open("w", encoding="utf-8") as file:
        json.dump(history, file, ensure_ascii=False, indent=2)


def show_memory_status():
    history = load_history()
    print("Jumlah pesan tersimpan:", len(history))
    print("Lokasi:", MEMORY_FILE)
