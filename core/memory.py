import json
import threading
from pathlib import Path
from datetime import datetime

MEMORY_FILE = Path(__file__).resolve().parent.parent / "memory" / "conversations.json"
_MEMORY_LOCK = threading.RLock()


def load_history():
    with _MEMORY_LOCK:
        if not MEMORY_FILE.exists():
            return []

        try:
            with MEMORY_FILE.open("r", encoding="utf-8") as file:
                data = json.load(file)
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []


def save_message(role, content):
    if role not in ("user", "assistant", "system"):
        raise ValueError("Peran pesan tidak dikenal.")

    with _MEMORY_LOCK:
        history = load_history()
        history.append({
            "role": role,
            "content": str(content),
            "time": datetime.now().isoformat(timespec="seconds")
        })
        history = history[-100:]

        MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        temporary_file = MEMORY_FILE.with_suffix(".json.tmp")

        with temporary_file.open("w", encoding="utf-8") as file:
            json.dump(history, file, ensure_ascii=False, indent=2)
            file.flush()

        temporary_file.replace(MEMORY_FILE)


def show_memory_status():
    history = load_history()
    print("Jumlah pesan tersimpan:", len(history))
    print("Lokasi:", MEMORY_FILE)
