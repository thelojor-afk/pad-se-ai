import subprocess
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CAPTURE_DIR = ROOT / "captures"
SCREENSHOT = CAPTURE_DIR / "chess_screen.png"


def capture_screen():
    CAPTURE_DIR.mkdir(exist_ok=True)

    result = subprocess.run(
        ["adb", "get-state"],
        capture_output=True,
        text=True,
        timeout=10
    )

    if result.returncode != 0 or "device" not in result.stdout:
        return {"error": "ADB tidak terhubung."}

    result = subprocess.run(
        ["adb", "shell", "screencap", "-p", "/sdcard/chess_screen.png"],
        capture_output=True,
        timeout=15
    )

    if result.returncode != 0:
        return {"error": "Gagal mengambil screenshot."}

    result = subprocess.run(
        ["adb", "pull", "/sdcard/chess_screen.png", str(SCREENSHOT)],
        capture_output=True,
        text=True,
        timeout=20
    )

    if result.returncode != 0:
        return {"error": "Gagal menyalin screenshot."}

    return {"path": str(SCREENSHOT)}


def inspect_image(path=None):
    path = Path(path) if path else SCREENSHOT

    if not path.exists():
        return {"error": "Gambar belum ditemukan."}

    try:
        with Image.open(path) as image:
            image = image.convert("RGB")
            width, height = image.size

            return {
                "path": str(path),
                "width": width,
                "height": height,
                "mode": image.mode,
                "format": "RGB",
            }
    except Exception as error:
        return {"error": str(error)}


def run():
    print("\n=== PAD SE AI CHESS VISION ===")
    result = capture_screen()

    if result.get("error"):
        print(result["error"])
        return

    info = inspect_image(result["path"])

    if info.get("error"):
        print(info["error"])
        return

    print("Screenshot berhasil diambil.")
    print("Resolusi:", info["width"], "x", info["height"])
    print("Lokasi:", info["path"])
    print("Tahap berikutnya: deteksi papan dan 64 kotak.")


if __name__ == "__main__":
    run()
