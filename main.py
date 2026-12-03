import os
import platform
from datetime import datetime
from core.assistant import respond

APP_NAME = "Pad SE AI"
VERSION = "0.1.0"

def show_status():
    print(f"\n{APP_NAME} v{VERSION}")
    print("Status: Siap dijalankan")
    print(f"Perangkat: {platform.machine()}")
    print(f"Android/OS: {platform.platform()}")
    print(f"Waktu: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Folder proyek: {os.getcwd()}")

def main():
    print("=" * 35)
    print("       PAD SE AI")
    print("   Personal AI Assistant")
    print("=" * 35)

    while True:
        print("\n1. Status sistem")
        print("2. Daftar kemampuan")
        print("0. Keluar")

        pilihan = input("\nPilih: ").strip()

        if pilihan == "1":
            show_status()
        elif pilihan == "2":
            print("\nKemampuan yang akan dikembangkan:")
            print("- AI Online")
            print("- AI Offline")
            print("- Screen Understanding")
            print("- OCR")
            print("- Android Control")
            print("- Skill Manager")
        elif pilihan == "0":
            print("Pad SE AI ditutup.")
            break
        else:
            print("\nPad SE AI:")
            try:
                result = respond(pilihan)
                if result:
                    print(result)
            except Exception as error:
                print("Perintah gagal diproses:", error)

if __name__ == "__main__":
    main()
