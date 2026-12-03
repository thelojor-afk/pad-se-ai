import subprocess
from difflib import SequenceMatcher
from skills.screen_analyzer import analyze_screen
from skills.target_locator import group_words, get_target_window_bounds
from skills.target_matcher import match_targets
from skills.target_memory import save_last_target


def normalize(value):
    return "".join(c for c in value.lower() if c.isalnum())


def verify_fresh_target(target, fresh, expected_package=None):
    """Verifikasi ulang target hanya di dalam jendela aplikasi yang sama."""
    if fresh.get("error"):
        return None

    try:
        width, height = map(int, fresh["resolution"].split("x"))
    except (KeyError, ValueError):
        return None

    window = get_target_window_bounds(width, height)
    if window.get("error"):
        return None

    if expected_package and window["package"] != expected_package:
        return None

    left, top, right, bottom = window["bounds"]

    app_elements = []
    for element in fresh.get("elements", []):
        x = element.get("center_x")
        y = element.get("center_y")

        if x is None:
            x = element.get("x", -1) + element.get("width", 0) / 2
        if y is None:
            y = element.get("y", -1) + element.get("height", 0) / 2

        if left <= x < right and top <= y < bottom:
            app_elements.append(element)

    old_text = normalize(target["text"])
    verified = []

    for item in group_words(app_elements):
        new_text = normalize(item.get("text", ""))

        if not new_text or item.get("confidence", 0) < 70:
            continue

        similarity = SequenceMatcher(None, old_text, new_text).ratio()
        dx = abs(item["x"] - target["center_x"])
        dy = abs(item["y"] - target["center_y"])

        if similarity >= 0.85 and dx <= 30 and dy <= 30:
            if not (left <= item["x"] < right and top <= item["y"] < bottom):
                continue
            verified.append(item)

    if len(verified) != 1:
        return None

    return verified[0]


def tap_target(keyword):
    results = match_targets(keyword)

    if not results:
        return f"Target '{keyword}' tidak ditemukan atau tidak cukup meyakinkan."

    initial_screen = analyze_screen(refresh=False)
    if initial_screen.get("error"):
        return "Gagal membaca layar awal. Ketukan dibatalkan."

    try:
        initial_width, initial_height = map(
            int, initial_screen["resolution"].split("x")
        )
    except (KeyError, ValueError):
        return "Resolusi layar awal tidak valid. Ketukan dibatalkan."

    initial_window = get_target_window_bounds(
        initial_width, initial_height
    )
    if initial_window.get("error"):
        return "Jendela target tidak dapat diverifikasi. Ketukan dibatalkan."

    expected_package = initial_window["package"]

    print("\\n=== PAD SE AI SMART TAP ===")
    print("Aplikasi target:", expected_package)
    print("Kandidat target:")

    for i, item in enumerate(results[:10], 1):
        print(
            f"{i}. {item['text']} "
            f"| Skor: {item['match_score']}% "
            f"| X:{item['center_x']} Y:{item['center_y']}"
        )

    choice = input("\\nPilih nomor (0 batal): ").strip()

    if not choice.isdigit():
        return "Pilihan tidak valid."

    index = int(choice)

    if index == 0:
        return "Ketukan dibatalkan."

    if index > min(len(results), 10):
        return "Nomor target tidak tersedia."

    target = results[index - 1]

    print("\\nTarget:", target["text"])
    print("Koordinat:", target["center_x"], target["center_y"])

    approval = input("Ketik SETUJU untuk melakukan tap: ").strip()

    if approval != "SETUJU":
        return "Ketukan dibatalkan."

    # Ambil ulang layar dan verifikasi kelompok teks.
    fresh = analyze_screen(refresh=True)
    current = verify_fresh_target(target, fresh, expected_package)

    if current is None:
        return (
            "Target berubah, berpindah, atau tidak unik. "
            "Ketukan dibatalkan demi keamanan."
        )

    x = current["x"]
    y = current["y"]

    try:
        width, height = map(int, fresh["resolution"].split("x"))
    except (KeyError, ValueError):
        return "Resolusi layar tidak valid. Ketukan dibatalkan."

    if not (0 <= x < width and 0 <= y < height):
        return "Koordinat di luar layar. Ketukan dibatalkan."

    check = subprocess.run(
        ["adb", "get-state"],
        capture_output=True,
        text=True,
        timeout=10
    )

    if check.returncode != 0 or check.stdout.strip() != "device":
        return "ADB tidak terhubung. Ketukan dibatalkan."

    tap = subprocess.run(
        ["adb", "shell", "input", "tap", str(x), str(y)],
        capture_output=True,
        text=True,
        timeout=10
    )

    if tap.returncode == 0:
        save_last_target(current["text"], x, y)
        return f"Perintah ketuk pada '{current['text']}' berhasil dikirim."

    return "Ketukan gagal: " + tap.stderr.strip()


def run(initial_keyword=None):
    keyword = initial_keyword or input("Tulisan target: ").strip()

    if not keyword:
        return "Kata kunci kosong."

    return tap_target(keyword)


if __name__ == "__main__":
    print(run())
