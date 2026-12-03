import platform
import shutil
from pathlib import Path

def run():
    print("\n=== INFORMASI PERANGKAT ===")
    print("Arsitektur:", platform.machine())
    print("Sistem:", platform.platform())

    total, used, free = shutil.disk_usage(Path.home())

    print("\n=== PENYIMPANAN TERMUX ===")
    print(f"Total: {total / 1024**3:.2f} GB")
    print(f"Terpakai: {used / 1024**3:.2f} GB")
    print(f"Tersedia: {free / 1024**3:.2f} GB")
