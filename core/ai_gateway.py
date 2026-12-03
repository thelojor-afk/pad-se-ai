import json
import os
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_FILE = ROOT / "config" / "settings.json"


def load_settings():
    with CONFIG_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def get_status():
    settings = load_settings()
    ai = settings.get("ai", {})
    provider = ai.get("provider", "none")
    api_key_ready = bool(os.getenv("GROQ_API_KEY")) if provider == "groq" else False

    return {
        "provider": provider,
        "endpoint": ai.get("endpoint", ""),
        "model": ai.get("model", ""),
        "api_key_ready": api_key_ready,
        "ready": api_key_ready and bool(ai.get("model"))
    }


def chat_completion(messages):
    status = get_status()

    if status["provider"] != "groq":
        return "Provider AI belum didukung."

    if not status["api_key_ready"]:
        return "API key Groq belum disetel."

    if not status["model"]:
        return "Model AI belum dipilih."

    settings = load_settings()
    timeout = settings["ai"].get("timeout_seconds", 30)

    payload = {
        "model": status["model"],
        "messages": messages,
        "temperature": 0.6,
        "max_tokens": 1024
    }

    request = urllib.request.Request(
        status["endpoint"],
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + os.environ["GROQ_API_KEY"],
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
            return result["choices"][0]["message"]["content"]

    except urllib.error.HTTPError as error:
        if error.code == 429:
            return "Kuota atau batas permintaan gratis tercapai. Coba lagi nanti."
        if error.code == 401:
            return "API key tidak valid. Periksa konfigurasi."
        return f"Groq mengembalikan kesalahan HTTP {error.code}."

    except urllib.error.URLError:
        return "Tidak dapat terhubung ke Groq. Periksa internet."

    except (KeyError, IndexError, ValueError):
        return "Format jawaban dari layanan AI tidak dikenali."

    except TimeoutError:
        return "Koneksi AI melewati batas waktu."


def show_status():
    status = get_status()

    print("\n=== PAD SE AI GATEWAY ===")
    print("Provider:", status["provider"])
    print("Model:", status["model"] or "Belum dipilih")
    print("API Key:", "Tersedia" if status["api_key_ready"] else "Belum disetel")
    print("Status:", "Siap" if status["ready"] else "Belum siap")
    print("Mode: Tidak ada koneksi otomatis")
