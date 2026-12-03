import subprocess
from skills.screen_analyzer import analyze_screen


def get_foreground_app():
    try:
        result = subprocess.run(
            ["adb", "shell", "dumpsys", "activity", "activities"],
            capture_output=True,
            text=True,
            timeout=15
        )

        for line in result.stdout.splitlines():
            if "mResumedActivity" in line or "topResumedActivity" in line:
                return line.strip()

        return "Aplikasi aktif tidak diketahui."
    except Exception as error:
        return f"Gagal membaca aplikasi aktif: {error}"


def get_screen_context():
    screen = analyze_screen(refresh=True)

    if screen.get("error"):
        return {"error": screen["error"]}

    try:
        width, height = map(int, screen["resolution"].split("x"))
    except (KeyError, ValueError):
        return {"error": "Resolusi layar tidak valid."}

    elements = []

    for item in screen.get("elements", []):
        text = item.get("text", "").strip()
        confidence = item.get("confidence", 0)

        if not text or confidence < 70:
            continue

        x = item["center_x"]
        y = item["center_y"]

        zone = (
            "atas" if y < height / 3
            else "tengah" if y < height * 2 / 3
            else "bawah"
        )

        elements.append({
            "text": text,
            "x": x,
            "y": y,
            "confidence": confidence,
            "zone": zone
        })

    return {
        "app": get_foreground_app(),
        "resolution": screen["resolution"],
        "total_elements": len(elements),
        "elements": elements,
        "texts": [item["text"] for item in elements]
    }


def run():
    context = get_screen_context()

    if context.get("error"):
        print(context["error"])
        return context

    print("\\n=== PAD SE AI SCREEN CONTEXT ===")
    print("Aplikasi aktif:", context["app"])
    print("Resolusi:", context["resolution"])
    print("Jumlah objek:", context["total_elements"])

    for item in context["elements"][:80]:
        print(
            f"- {item['text']} | Zona: {item['zone']} "
            f"| X:{item['x']} Y:{item['y']} "
            f"| OCR:{item['confidence']:.1f}%"
        )

    return context


if __name__ == "__main__":
    run()
