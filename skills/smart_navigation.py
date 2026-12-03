import subprocess
import re


def get_screen_size():
    result = subprocess.run(
        ["adb", "shell", "wm", "size"],
        capture_output=True,
        text=True,
        timeout=10
    )

    if result.returncode != 0:
        return None

    dimensions = re.findall(r"(\d+)x(\d+)", result.stdout)

    if not dimensions:
        return None

    return tuple(map(int, dimensions[-1]))


def execute_navigation(action):
    check = subprocess.run(
        ["adb", "get-state"],
        capture_output=True,
        text=True,
        timeout=10
    )

    if check.returncode != 0 or "device" not in check.stdout:
        print("ADB tidak terhubung.")
        return

    size = get_screen_size()

    if not size:
        print("Ukuran layar tidak diketahui.")
        return

    width, height = size

    actions = {
        "1": ("Layar utama", ["adb", "shell", "input", "keyevent", "3"]),
        "2": ("Kembali", ["adb", "shell", "input", "keyevent", "4"]),
        "3": ("Aplikasi terbaru", ["adb", "shell", "input", "keyevent", "187"]),
        "4": (
            "Panel notifikasi",
            [
                "adb", "shell", "input", "swipe",
                str(width // 2), "0",
                str(width // 2), str(int(height * 0.7)),
                "400"
            ]
        )
    }

    if action not in actions:
        print("Pilihan tidak valid.")
        return

    name, command = actions[action]

    print("\nNavigasi:", name)
    approval = input("Ketik SETUJU untuk menjalankan: ").strip()

    if approval != "SETUJU":
        print("Navigasi dibatalkan.")
        return

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=10
    )

    if result.returncode == 0:
        print("Perintah navigasi berhasil dikirim.")
    else:
        print("Navigasi gagal:", result.stderr)



def run(initial_action=None):
    if initial_action:
        aliases = {
            "home": "1",
            "back": "2",
            "recent": "3",
            "notifications": "4",
        }
        choice = aliases.get(initial_action.lower().strip())
        if not choice:
            return "Perintah navigasi tidak dikenal."
        return execute_navigation(choice)

    print("\\n=== PAD SE AI SMART NAVIGATION ===")
    print("1. Layar utama")
    print("2. Kembali")
    print("3. Aplikasi terbaru")
    print("4. Buka panel notifikasi")
    print("0. Batal")

    choice = input("\\nPilih navigasi: ").strip()

    if choice == "0":
        print("Dibatalkan.")
        return

    execute_navigation(choice)


if __name__ == "__main__":
    run()
