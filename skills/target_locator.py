from difflib import SequenceMatcher
import re
import subprocess
from statistics import median
from skills.screen_analyzer import analyze_screen


def normalize(value):
    return "".join(c for c in value.lower() if c.isalnum())


def group_words(elements):
    words = [
        item for item in elements
        if item.get("text", "").strip()
        and item.get("confidence", 0) >= 70
    ]
    words.sort(key=lambda w: (w["center_y"], w["x"]))

    lines = []
    for word in words:
        selected = None
        for line in lines:
            avg_y = sum(w["center_y"] for w in line) / len(line)
            tolerance = max(
                word["height"],
                median([w["height"] for w in line])
            ) * 0.65
            if abs(word["center_y"] - avg_y) <= tolerance:
                selected = line
                break
        if selected is None:
            lines.append([word])
        else:
            selected.append(word)

    groups = []
    for line in lines:
        line.sort(key=lambda w: w["x"])
        current = []
        for word in line:
            if current:
                previous = current[-1]
                gap = word["x"] - (previous["x"] + previous["width"])
                typical = median(
                    [w["height"] for w in current + [word]]
                )
                if gap > max(24, typical * 2.5):
                    groups.append(current)
                    current = []
            current.append(word)
        if current:
            groups.append(current)

    result = []
    for group in groups:
        left = min(w["x"] for w in group)
        top = min(w["y"] for w in group)
        right = max(w["x"] + w["width"] for w in group)
        bottom = max(w["y"] + w["height"] for w in group)
        result.append({
            "text": " ".join(w["text"] for w in group),
            "x": (left + right) // 2,
            "y": (top + bottom) // 2,
            "confidence": round(
                sum(w["confidence"] for w in group) / len(group), 1
            ),
            "word_count": len(group),
        })
    return result




def get_target_window_bounds(screen_width, screen_height):
    """Membaca batas jendela aplikasi top resumed."""

    try:
        activities = subprocess.run(
            ["adb", "shell", "dumpsys", "activity", "activities"],
            capture_output=True, text=True, timeout=15
        )
        windows = subprocess.run(
            ["adb", "shell", "dumpsys", "window"],
            capture_output=True, text=True, timeout=15
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"error": str(error)}

    if activities.returncode != 0 or windows.returncode != 0:
        return {"error": "Gagal membaca informasi jendela melalui ADB."}

    records = re.findall(
        r"topResumedActivity=ActivityRecord\{[^}]*?\s"
        r"(?:u\d+\s+)?([A-Za-z0-9_.]+)/",
        activities.stdout
    )
    if not records:
        return {"error": "Aplikasi target tidak ditemukan."}

    package = records[-1]
    pattern = (
        rf"Window #[^\n]*\s{re.escape(package)}/[^\n]*:"
        rf"(.*?)(?=\n  Window #|\Z)"
    )
    match = re.search(pattern, windows.stdout, re.S)

    if not match:
        return {"error": f"Jendela {package} tidak ditemukan."}

    frame = re.search(
        r"mLastReportedFrames=ClientWindowFrames\{frame="
        r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]",
        match.group(1)
    )
    if not frame:
        return {"error": "Batas koordinat jendela tidak ditemukan."}

    left, top, right, bottom = map(int, frame.groups())

    if not (
        0 <= left < right <= screen_width
        and 0 <= top < bottom <= screen_height
    ):
        return {"error": "Batas jendela tidak sesuai resolusi layar."}

    return {"package": package, "bounds": (left, top, right, bottom)}


def find_targets(keyword="", zone=None):
    screen = analyze_screen(refresh=True)
    if screen.get("error"):
        return {"error": screen["error"], "matches": []}

    try:
        width, height = map(int, screen["resolution"].split("x"))
    except (KeyError, ValueError):
        return {"error": "Resolusi layar tidak valid.", "matches": []}

    window = get_target_window_bounds(width, height)
    if window.get("error"):
        return {"error": window["error"], "matches": []}

    left, top, right, bottom = window["bounds"]
    app_elements = []

    for element in screen.get("elements", []):
        x = element.get("center_x")
        y = element.get("center_y")

        if x is None:
            x = element.get("x", -1) + element.get("width", 0) / 2
        if y is None:
            y = element.get("y", -1) + element.get("height", 0) / 2

        if left <= x < right and top <= y < bottom:
            app_elements.append(element)

    objects = group_words(app_elements)
    query = normalize(keyword)
    matches = []

    for item in objects:
        x, y = item["x"], item["y"]
        current_zone = (
            "atas" if y < height / 3
            else "tengah" if y < height * 2 / 3
            else "bawah"
        )

        if zone and current_zone != zone:
            continue

        candidate = normalize(item["text"])

        # Abaikan teks yang terlalu pendek.
        if len(candidate) < 3:
            continue

        score = 100.0
        if query:
            score = SequenceMatcher(None, query, candidate).ratio() * 100

            # Frasa harus cocok secara utuh atau cukup mirip.
            if query not in candidate and score < 75:
                continue

        matches.append({
            **item,
            "zone": current_zone,
            "match_score": round(score, 1),
        })

    matches.sort(
        key=lambda item: (
            item["match_score"],
            item["confidence"],
            item["word_count"],
        ),
        reverse=True,
    )

    # Hilangkan hasil duplikat yang sangat berdekatan.
    unique = []
    for item in matches:
        duplicate = False

        for saved in unique:
            same_text = (
                normalize(item["text"]) == normalize(saved["text"])
            )
            near_position = (
                abs(item["x"] - saved["x"]) <= 35
                and abs(item["y"] - saved["y"]) <= 35
            )

            if same_text and near_position:
                duplicate = True
                break

        if not duplicate:
            unique.append(item)

    return {
        "resolution": screen["resolution"],
        "zone": zone,
        "keyword": keyword,
        "raw_word_count": len(screen.get("elements", [])),
        "target_package": window["package"],
        "target_bounds": window["bounds"],
        "filtered_word_count": len(app_elements),
        "total": len(unique),
        "matches": unique,
    }


def run(keyword="", zone=None):
    result = find_targets(keyword, zone)
    if result.get("error"):
        return result["error"]

    print("\n=== PAD SE AI TARGET LOCATOR ===")
    print("Pencarian:", keyword or "SEMUA OBJEK")
    print("Zona:", zone or "semua")
    print("Kata OCR:", result["raw_word_count"])
    print("Objek teks:", result["total"])

    for i, item in enumerate(result["matches"][:30], 1):
        print(
            f"{i}. {item['text']} | {item['zone']} "
            f"| X:{item['x']} Y:{item['y']} "
            f"| OCR:{item['confidence']}% "
            f"| Kata:{item['word_count']}"
        )
    return result


if __name__ == "__main__":
    run()
