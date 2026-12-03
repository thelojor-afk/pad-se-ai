import subprocess
import difflib
from skills.app_catalog import get_app_catalog
from skills.app_info import get_app_info

from skills.app_names import get_app_name

APP_ALIASES = {
    "com.whatsapp": ["wa", "wa biasa", "whatsapp"],
    "com.whatsapp.w4b": ["wab", "wa bisnis", "whatsapp bisnis"],
    "com.android.chrome": ["chrome", "browser", "peramban"],
    "com.google.android.youtube": ["yt", "youtube"],
    "com.google.android.apps.youtube.music": ["yt music", "youtube music"],
    "com.android.settings": ["setelan", "pengaturan", "settings"],
    "com.google.android.gm": ["gmail", "email"],
    "com.google.android.apps.maps": ["maps", "peta"],
    "com.android.camera": ["kamera", "camera"],
    "com.android.dialer": ["telepon", "phone"],
    "com.android.contacts": ["kontak", "contacts"],
}


def adb(command):
    return subprocess.run(
        ["adb"] + command,
        capture_output=True,
        text=True,
        timeout=20
    )


def run(initial_keyword=None):
    print("\n=== PAD SE AI APP LAUNCHER ===")

    devices = adb(["devices"])
    connected = [
        line for line in devices.stdout.splitlines()[1:]
        if line.strip().endswith("\tdevice")
    ]

    if not connected:
        return "ADB belum terhubung. Aktifkan Wireless Debugging."

    catalog = get_app_catalog()

    if "error" in catalog:
        return "Gagal membaca katalog aplikasi: " + catalog["error"]

    packages = sorted(catalog["apps"].keys())

    if not packages:
        return "Tidak ditemukan aplikasi pihak ketiga."

    print("Jumlah aplikasi Launcher:", len(packages))
    keyword = (initial_keyword or input("Cari aplikasi (nama atau paket): ")).strip().lower()

    if not keyword:
        return "Pencarian dibatalkan."

    matches = []
    fuzzy_matches = []

    normalize = lambda value: "".join(
        char for char in value.lower() if char.isalnum()
    )
    query = normalize(keyword)

    for package in packages:
        name = get_app_name(package)
        searchable = [name, package] + APP_ALIASES.get(package, [])
        normalized = [normalize(item) for item in searchable]
        normalized = [item for item in normalized if item]

        if query in normalized:
            matches.append((name, package))
            continue

        if any(query in item for item in normalized):
            matches.append((name, package))
            continue

        if len(query) >= 4:
            score = max(
                difflib.SequenceMatcher(None, query, item).ratio()
                for item in normalized
            )
            if score >= 0.72:
                fuzzy_matches.append((name, package, score))

    if not matches:
        fuzzy_matches.sort(key=lambda item: item[2], reverse=True)
        matches = [
            (name, package)
            for name, package, score in fuzzy_matches[:10]
        ]

    if not matches:
        return "Aplikasi tidak ditemukan."

    print("\nAplikasi ditemukan:")
    for index, (name, package) in enumerate(matches[:30], 1):
        print(f"{index}. {name} ({package})")

    try:
        choice = int(input("\nPilih nomor (0 untuk batal): "))
    except ValueError:
        return "Pilihan tidak valid."

    if choice == 0:
        return "Pembukaan aplikasi dibatalkan."

    if choice < 1 or choice > min(len(matches), 30):
        return "Nomor pilihan tidak tersedia."

    name, package = matches[choice - 1]

    print(f"\nAplikasi: {name}")
    print("Paket:", package)

    info = get_app_info(package)
    if not info:
        return "Aktivitas aplikasi tidak ditemukan. Pembukaan dibatalkan."

    print("Aktivitas:", info["activity"])
    approval = input("Ketik SETUJU untuk membuka aplikasi: ").strip()

    if approval != "SETUJU":
        return "Pembukaan aplikasi dibatalkan."

    print("Membuka aplikasi...")
    launch = adb([
        "shell", "monkey", "-p", package,
        "-c", "android.intent.category.LAUNCHER", "1"
    ])

    if launch.returncode == 0:
        return f"Perintah membuka {name} telah dikirim."

    return f"Gagal membuka aplikasi: {launch.stderr.strip()}"


if __name__ == "__main__":
    print(run())
