import subprocess
import re


def get_app_info(package):
    try:
        result = subprocess.run(
            ["adb", "shell", "cmd", "package", "resolve-activity",
             "--brief", "-a", "android.intent.action.MAIN",
             "-c", "android.intent.category.LAUNCHER", package],
            capture_output=True,
            text=True,
            timeout=15
        )

        component = result.stdout.strip().splitlines()

        if result.returncode != 0 or not component:
            return None

        activity = component[-1].strip()

        if "/" not in activity:
            return None

        return {
            "package": package,
            "activity": activity
        }

    except Exception:
        return None


def run():
    package = input("Masukkan nama paket aplikasi: ").strip()

    if not re.fullmatch(r"[A-Za-z0-9._]+", package):
        return "Nama paket tidak valid."

    info = get_app_info(package)

    if not info:
        return "Informasi aktivitas aplikasi tidak ditemukan."

    print("\n=== INFORMASI APLIKASI ===")
    print("Paket:", info["package"])
    print("Aktivitas:", info["activity"])

    return "Informasi berhasil dibaca."
