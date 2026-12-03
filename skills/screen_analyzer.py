import csv
from pathlib import Path
from PIL import Image
from skills.screen_reader import read_screen

ROOT = Path(__file__).resolve().parent.parent
TSV_FILE = ROOT / "captures" / "screen_data.tsv"
SCREENSHOT = ROOT / "captures" / "screen.png"


def get_screen_resolution():
    try:
        with Image.open(SCREENSHOT) as image:
            return image.size
    except Exception:
        return None


def analyze_screen(refresh=True):
    if refresh:
        result = read_screen()
        known_errors = (
            "Tablet belum terhubung melalui ADB.",
            "Gagal mengambil screenshot.",
            "Gagal menyimpan screenshot.",
        )

        if not result or result in known_errors or result.startswith("OCR gagal:"):
            return {"error": result}

        import subprocess
        with TSV_FILE.open("w", encoding="utf-8") as output:
            process = subprocess.run(
                ["tesseract", str(SCREENSHOT), "stdout",
                 "-l", "ind+eng", "tsv"],
                capture_output=True,
                text=True
            )
            if process.returncode != 0:
                return {"error": "Gagal memperbarui data OCR."}
            output.write(process.stdout)

    if not TSV_FILE.exists():
        return {"error": "Data OCR belum tersedia."}

    resolution = get_screen_resolution()
    if not resolution:
        return {"error": "Resolusi screenshot tidak dapat dibaca."}

    width_screen, height_screen = resolution
    elements = []

    with TSV_FILE.open(encoding="utf-8") as file:
        reader = csv.DictReader(file, delimiter="\t")

        for row in reader:
            text = row["text"].strip()

            if not text or int(row["level"]) != 5:
                continue

            x = int(row["left"])
            y = int(row["top"])
            width = int(row["width"])
            height = int(row["height"])

            elements.append({
                "text": text,
                "x": x,
                "y": y,
                "width": width,
                "height": height,
                "center_x": x + width // 2,
                "center_y": y + height // 2,
                "confidence": float(row["conf"])
            })

    return {
        "resolution": f"{width_screen}x{height_screen}",
        "total_elements": len(elements),
        "elements": elements
    }


def run():
    result = analyze_screen()

    if "error" in result:
        print(result["error"])
        return result

    print("\\n=== PAD SE AI SCREEN ANALYZER ===")
    print("Resolusi:", result["resolution"])
    print("Elemen ditemukan:", result["total_elements"])

    for item in result["elements"]:
        print(
            f"{item['text']} | "
            f"X:{item['center_x']} "
            f"Y:{item['center_y']} | "
            f"Akurasi:{item['confidence']:.1f}"
        )

    return result


if __name__ == "__main__":
    run()
