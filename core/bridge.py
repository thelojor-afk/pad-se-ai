import json
import hmac
import threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from core.assistant import respond
from core.memory import save_message

HOST = "127.0.0.1"
PORT = 8766
TOKEN_FILE = Path(__file__).resolve().parent.parent / "config" / "bridge_token.txt"
MAX_BODY = 16 * 1024
_CONVERSATION_LOCK = threading.Lock()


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

    def do_GET(self):
        if self.path == "/health":
            return self.send_json(200, {
                "status": "aktif",
                "app": "Pad SE AI"
            })
        self.send_json(404, {"error": "Endpoint tidak ditemukan."})

    def do_POST(self):
        if self.path != "/chat":
            return self.send_json(404, {"error": "Endpoint tidak ditemukan."})

        supplied = self.headers.get("Authorization", "")
        expected = "Bearer " + load_token()

        if not hmac.compare_digest(supplied, expected):
            return self.send_json(401, {"error": "Token tidak valid."})

        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size < 1 or size > MAX_BODY:
                return self.send_json(413, {"error": "Ukuran pesan tidak valid."})

            payload = json.loads(self.rfile.read(size).decode("utf-8"))
            message = payload.get("message", "")

            if not isinstance(message, str) or not message.strip():
                return self.send_json(400, {"error": "Pesan kosong."})

            message = message.strip()

            # Satu giliran percakapan diselesaikan utuh agar dua request
            # bersamaan tidak menyisipkan pesan ke konteks satu sama lain.
            with _CONVERSATION_LOCK:
                save_message("user", message)
                answer = respond(message)
                answer = str(answer or "Belum ada jawaban.")
                save_message("assistant", answer)

            return self.send_json(200, {"reply": answer})

        except Exception:
            return self.send_json(500, {
                "error": "Mesin Pad SE AI gagal memproses pesan."
            })

    def log_message(self, format, *args):
        pass


def main():
    token = load_token()
    if not token:
        raise RuntimeError("Token bridge kosong.")

    server = ThreadingHTTPServer((HOST, PORT), BridgeHandler)
    print(f"Pad SE AI Bridge aktif di http://{HOST}:{PORT}")
    print("Tekan Ctrl+C untuk menghentikan.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nBridge dihentikan.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
