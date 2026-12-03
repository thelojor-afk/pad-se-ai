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


def swipe(direction):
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
    cx = width // 2
    cy = height // 2

    movements = {
        "atas": (cx, int(height * 0.80), cx, int(height * 0.25)),
        "bawah": (cx, int(height * 0.25), cx, int(height * 0.80)),
        "kiri": (int(width * 0.80), cy, int(width * 0.20), cy),
        "kanan": (int(width * 0.20), cy, int(width * 0.80), cy)
    }

    if direction not in movements:
        print("Arah tidak dikenal.")
        return

    x1, y1, x2, y2 = movements[direction]

    print("\n=== PRATINJAU SMART SWIPE ===")
    print("Arah:", direction)
    print("Dari:", x1, y1)
    print("Ke:", x2, y2)

    approval = input(
        "\nKetik SETUJU untuk melakukan swipe: "
    ).strip()

    if approval != "SETUJU":
        print("Swipe dibatalkan.")
        return

    result = subprocess.run(
        [
            "adb", "shell", "input", "swipe",
            str(x1), str(y1),
            str(x2), str(y2),
            "400"
        ],
        capture_output=True,
        text=True,
        timeout=10
    )

    if result.returncode == 0:
        print("Perintah swipe berhasil dikirim.")
    else:
        print("Swipe gagal:", result.stderr)


def run(initial_direction=None):
    if initial_direction:
        direction = initial_direction.lower().strip()
        if direction not in ('atas', 'bawah', 'kiri', 'kanan'):
            return 'Arah geser tidak dikenal.'
        return swipe(direction)

    print("\n=== PAD SE AI SMART SWIPE ===")
    print("1. Geser atas")
    print("2. Geser bawah")
    print("3. Geser kiri")
    print("4. Geser kanan")
    print("0. Batal")

    options = {
        "1": "atas",
        "2": "bawah",
        "3": "kiri",
        "4": "kanan"
    }

    choice = input("\nPilih arah: ").strip()

    if choice == "0":
        print("Dibatalkan.")
        return

    direction = options.get(choice)

    if not direction:
        print("Pilihan tidak valid.")
        return

    swipe(direction)


if __name__ == "__main__":
    run()
