import json
from datetime import datetime
from pathlib import Path

try:
    # Import ketika dipakai sebagai paket core.pad_mobile pada pengujian lokal.
    from .offline_conversation import reply_offline
except ImportError:
    # Import ketika Chaquopy memuat folder core/ sebagai source root.
    from offline_conversation import reply_offline


def respond(message, data_dir):
    """Jalankan percakapan offline dan simpan riwayat di penyimpanan privat aplikasi."""
    text = str(message or "").strip()
    if not text:
        return "Silakan sampaikan pesan terlebih dahulu."

    memory_dir = Path(data_dir) / "pad_se_ai"
    memory_dir.mkdir(parents=True, exist_ok=True)
    memory_file = memory_dir / "conversations.json"

    try:
        history = json.loads(memory_file.read_text(encoding="utf-8"))
        if not isinstance(history, list):
            history = []
    except (OSError, ValueError, TypeError):
        history = []

    answer = reply_offline(text, history=history)
    if answer is None:
        answer = (
            "Saya Pad SE AI. Mesin percakapan offline dasar sudah aktif, "
            "tetapi saya belum memiliki pengetahuan untuk menjawab topik itu. "
            "Hubungkan layanan AI online melalui Termux untuk jawaban yang lebih luas."
        )

    now = datetime.now().isoformat(timespec="seconds")
    history.extend([
        {"role": "user", "content": text, "time": now},
        {"role": "assistant", "content": str(answer), "time": now},
    ])
    history = history[-100:]

    temporary = memory_file.with_suffix(".json.tmp")
    temporary.write_text(
        json.dumps(history, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    temporary.replace(memory_file)
    return str(answer)
