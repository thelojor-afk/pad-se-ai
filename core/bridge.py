import json
import hmac
import base64
import binascii
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO

from PIL import Image

from core.assistant import respond
from core.memory import save_message

HOST = "127.0.0.1"
PORT = 8766
TOKEN_FILE = Path(__file__).resolve().parent.parent / "config" / "bridge_token.txt"
ROOT = Path(__file__).resolve().parent.parent
CAPTURE_DIR = ROOT / "captures"
MAX_BODY = 16 * 1024
MAX_SCREENSHOT_BODY = 18 * 1024 * 1024


def load_token():
    if not TOKEN_FILE.is_file():
        raise RuntimeError("Token bridge belum dibuat.")
    return TOKEN_FILE.read_text(encoding="utf-8").strip()


class BridgeHandler(BaseHTTPRequestHandler):
    def send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _authorized(self):
        supplied = self.headers.get("Authorization", "")
        expected = "Bearer " + load_token()
        return hmac.compare_digest(supplied, expected)

    def do_GET(self):
        if self.path == "/health":
            return self.send_json(200, {
                "status": "aktif",
                "app": "Pad SE AI"
            })
        self.send_json(404, {"error": "Endpoint tidak ditemukan."})

    def do_POST(self):
        if self.path not in ("/chat", "/chess/screenshot"):
            return self.send_json(404, {"error": "Endpoint tidak ditemukan."})

        try:
            if not self._authorized():
                return self.send_json(401, {"error": "Token tidak valid."})

            size = int(self.headers.get("Content-Length", "0"))
            limit = MAX_SCREENSHOT_BODY if self.path == "/chess/screenshot" else MAX_BODY
            if size < 1 or size > limit:
                return self.send_json(413, {"error": "Ukuran permintaan tidak valid."})

            payload = json.loads(self.rfile.read(size).decode("utf-8"))

            if self.path == "/chess/screenshot":
                encoded = payload.get("image_base64", "")
                if not isinstance(encoded, str) or not encoded:
                    return self.send_json(400, {"error": "Data screenshot kosong."})
                try:
                    raw = base64.b64decode(encoded, validate=True)
                    if len(raw) > 12 * 1024 * 1024:
                        return self.send_json(413, {"error": "Screenshot terlalu besar."})
                    with Image.open(BytesIO(raw)) as image:
                        image.verify()
                    with Image.open(BytesIO(raw)) as image:
                        width, height = image.size
                        if image.format != "PNG":
                            return self.send_json(415, {"error": "Screenshot harus PNG."})
                    CAPTURE_DIR.mkdir(parents=True, exist_ok=True)
                    destination = CAPTURE_DIR / "chess_screen.png"
                    destination.write_bytes(raw)
                except (binascii.Error, OSError, ValueError):
                    return self.send_json(400, {"error": "File screenshot tidak valid."})

                return self.send_json(200, {
                    "ok": True,
                    "saved": str(destination),
                    "width": width,
                    "height": height,
                    "message": (
                        "Screenshot Android berhasil diterima. Tahap berikutnya "
                        "adalah menentukan area papan; deteksi papan otomatis "
                        "belum tersedia."
                    )
                })

            message = payload.get("message", "")
            if not isinstance(message, str) or not message.strip():
                return self.send_json(400, {"error": "Pesan kosong."})

            message = message.strip()
            save_message("user", message)
            answer = respond(message)
            answer = str(answer or "Belum ada jawaban.")
            save_message("assistant", answer)
            return self.send_json(200, {"reply": answer})

        except Exception:
            return self.send_json(500, {
                "error": "Mesin Pad SE AI gagal memproses permintaan."
            })

    def log_message(self, format, *args):
        pass


def main():
    token = load_token()
    if not token:
        raise RuntimeError("Token bridge kosong.")

    server = ThreadingHTTPServer((HOST, PORT), BridgeHandler)
    print(f"Pad SE AI Bridge aktif di http://{HOST}:{PORT}")
    print("Endpoint Chess Vision: POST /chess/screenshot")
    print("Tekan Ctrl+C untuk menghentikan.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nBridge dihentikan.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
