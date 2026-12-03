from difflib import SequenceMatcher
from skills.screen_analyzer import analyze_screen


def normalize(value):
    return "".join(c for c in value.lower() if c.isalnum())


def verify_target(keyword):
    result = analyze_screen(refresh=True)

    if "error" in result:
        print("Gagal membaca layar:", result["error"])
        return []

    try:
        width, height = map(int, result["resolution"].split("x"))
    except (KeyError, ValueError):
        return []

    query = normalize(keyword)
    if not query:
        return []

    verified = []

    for item in result["elements"]:
        text = item.get("text", "")
        candidate = normalize(text)

        if not candidate:
            continue

        exact = query in candidate or candidate in query
        fuzzy = (
            len(query) >= 5
            and SequenceMatcher(None, query, candidate).ratio() >= 0.78
            and query[:3] == candidate[:3]
        )
        if not exact and not fuzzy:
            continue

        x = item["x"]
        y = item["y"]
        w = item["width"]
        h = item["height"]
        confidence = item["confidence"]

        valid = (
            confidence >= 70
            and w > 2 and h > 2
            and x >= 0 and y >= 0
            and x + w <= width
            and y + h <= height
        )

        if not valid:
            continue

        cx = item["center_x"]
        cy = item["center_y"]

        zone = (
            "Atas" if cy < height / 3
            else "Tengah" if cy < height * 2 / 3
            else "Bawah"
        )

        verified.append({
            "text": text,
            "x": x, "y": y,
            "width": w, "height": h,
            "center_x": cx, "center_y": cy,
            "confidence": confidence,
            "zone": zone
        })

    return verified


def run():
    keyword = input("Masukkan tulisan target: ").strip()
    if not keyword:
        print("Kata kunci kosong.")
        return

    matches = verify_target(keyword)
    print("\\n=== VERIFIKASI TARGET ===")
    print("Target valid:", len(matches))

    for i, item in enumerate(matches, 1):
        print(f"{i}. {item['text']} | {item['zone']} | "
              f"X={item['center_x']} Y={item['center_y']} | "
              f"OCR={item['confidence']:.1f}%")


if __name__ == "__main__":
    run()
