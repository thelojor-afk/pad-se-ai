import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAMES_FILE = ROOT / "memory" / "app_names.json"

APP_NAMES = {
    "com.android.chrome": "Google Chrome",
    "com.google.android.youtube": "YouTube",
    "com.google.android.apps.youtube.music": "YouTube Music",
    "com.whatsapp": "WhatsApp",
    "com.whatsapp.w4b": "WhatsApp Business",
    "com.google.android.gm": "Gmail",
    "com.google.android.apps.maps": "Google Maps",
    "com.google.android.googlequicksearchbox": "Google",
    "com.google.android.apps.photos": "Google Photos",
    "com.google.android.apps.docs": "Google Drive",
    "com.google.android.calendar": "Google Calendar",
    "com.google.android.keep": "Google Keep",
    "com.android.settings": "Pengaturan",
    "com.android.camera": "Kamera",
    "com.android.dialer": "Telepon",
    "com.android.contacts": "Kontak",
    "org.telegram.messenger": "Telegram",
    "com.facebook.katana": "Facebook",
    "com.instagram.android": "Instagram",
    "com.spotify.music": "Spotify",
}


def load_custom_names():
    try:
        with NAMES_FILE.open(encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def get_app_name(package):
    custom_names = load_custom_names()

    return (
        custom_names.get(package)
        or APP_NAMES.get(package)
        or package.split(".")[-1].replace("_", " ").title()
    )


def save_app_name(package, name):
    if not package or not name:
        return False

    custom_names = load_custom_names()
    custom_names[package] = name.strip()

    NAMES_FILE.parent.mkdir(parents=True, exist_ok=True)
    with NAMES_FILE.open("w", encoding="utf-8") as file:
        json.dump(custom_names, file, ensure_ascii=False, indent=2)

    return True
