import subprocess
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
CAPTURE_DIR = ROOT / "captures"

SCREEN_FILE = CAPTURE_DIR / "screen.png"
TEXT_FILE = CAPTURE_DIR / "screen_text.txt"


def run_command(command):
    return subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=30
    )


def read_screen():
    CAPTURE_DIR.mkdir(parents=True, exist_ok=True)

    # Periksa koneksi ADB
    check = run_command(["adb", "get-state"])

    if check.returncode != 0 or "device" not in check.stdout:
        return "Tablet belum terhubung melalui ADB."

    # Ambil screenshot
    shot = run_command([
        "adb", "shell", "screencap",
        "-p", "/sdcard/pad-se-ai-screen.png"
    ])

    if shot.returncode != 0:
        return "Gagal mengambil screenshot."

    pull = run_command([
        "adb", "pull",
        "/sdcard/pad-se-ai-screen.png",
        str(SCREEN_FILE)
    ])

    if pull.returncode != 0:
        return "Gagal menyimpan screenshot."

    # Jalankan OCR Indonesia + Inggris
    ocr = run_command([
        "tesseract",
        str(SCREEN_FILE),
        "stdout",
        "-l", "ind+eng",
        "--oem", "1"
    ])

    if ocr.returncode != 0:
        return "OCR gagal: " + ocr.stderr.strip()

    text = ocr.stdout.strip()

    TEXT_FILE.write_text(
        text,
        encoding="utf-8"
    )

    return text if text else "Tidak ditemukan tulisan pada layar."


def main():
    print("\n=== PAD SE AI SCREEN READER ===")
    print("Membaca layar tablet...\n")

    result = read_screen()

    print(result)

    print("\nScreenshot:", SCREEN_FILE)
    print("Hasil OCR:", TEXT_FILE)


if __name__ == "__main__":
    main()
def run():
    main()
