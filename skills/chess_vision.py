"""Chessboard image utilities for Pad SE AI.

This module deliberately separates board geometry from piece recognition.
A square grid can be measured reliably once the board rectangle is calibrated;
piece identity must not be guessed from color or OCR.
"""
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw
import chess

ROOT = Path(__file__).resolve().parent.parent
CAPTURE_DIR = ROOT / "captures"
SCREENSHOT = CAPTURE_DIR / "chess_screen.png"
BOARD_PREVIEW = CAPTURE_DIR / "chess_board_grid.png"
BOARD_MIN_SIZE = 160


def capture_screen():
    CAPTURE_DIR.mkdir(parents=True, exist_ok=True)
    try:
        check = subprocess.run(
            ["adb", "get-state"], capture_output=True, text=True, timeout=10
        )
        if check.returncode != 0 or "device" not in check.stdout:
            return {"error": "ADB tidak terhubung. Aktifkan Wireless debugging lalu hubungkan ADB."}

        shot = subprocess.run(
            ["adb", "shell", "screencap", "-p", "/sdcard/chess_screen.png"],
            capture_output=True, timeout=15
        )
        if shot.returncode != 0:
            return {"error": "Gagal mengambil screenshot dari perangkat."}

        pull = subprocess.run(
            ["adb", "pull", "/sdcard/chess_screen.png", str(SCREENSHOT)],
            capture_output=True, text=True, timeout=20
        )
        if pull.returncode != 0:
            return {"error": "Screenshot gagal disalin ke penyimpanan Pad SE AI."}
        return {"path": str(SCREENSHOT)}
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"error": f"ADB tidak dapat dijalankan: {error}"}


def inspect_image(path=None):
    image_path = Path(path) if path else SCREENSHOT
    if not image_path.is_file():
        return {"error": "Gambar belum ditemukan."}
    try:
        with Image.open(image_path) as image:
            return {
                "path": str(image_path),
                "width": image.width,
                "height": image.height,
                "mode": image.mode,
                "format": image.format,
            }
    except Exception as error:
        return {"error": f"Gambar tidak dapat dibaca: {error}"}


def _validate_box(box, image_width, image_height):
    if not isinstance(box, (list, tuple)) or len(box) != 4:
        return "Koordinat papan harus berupa [x, y, lebar, tinggi]."
    if any(not isinstance(value, int) or isinstance(value, bool) for value in box):
        return "Semua koordinat papan harus berupa bilangan bulat."
    x, y, width, height = box
    if x < 0 or y < 0 or width < BOARD_MIN_SIZE or height < BOARD_MIN_SIZE:
        return f"Area papan terlalu kecil atau koordinat negatif (minimum {BOARD_MIN_SIZE}px)."
    if x + width > image_width or y + height > image_height:
        return "Area papan melewati batas screenshot."
    if abs(width - height) / max(width, height) > 0.035:
        return "Area papan harus berbentuk persegi; selisih lebar/tinggi maksimal 3,5%."
    return None


def analyze_board(path=None, board_box=None, orientation="white"):
    """Crop a calibrated chessboard and return all 64 square coordinates.

    board_box is (left, top, width, height) in original screenshot pixels.
    orientation='white' means White is at the bottom; 'black' means Black is.
    """
    image_path = Path(path) if path else SCREENSHOT
    if orientation not in ("white", "black"):
        return {"error": "Orientasi harus 'white' atau 'black'."}
    if not image_path.is_file():
        return {"error": "Screenshot belum ditemukan."}
    if board_box is None:
        info = inspect_image(image_path)
        if info.get("error"):
            return info
        return {
            "error": "Area papan belum dikalibrasi.",
            "image": info,
            "next_step": "Tentukan [x, y, lebar, tinggi] area papan pada screenshot, lalu panggil analyze_board(path, board_box=[x,y,lebar,tinggi]).",
        }

    try:
        with Image.open(image_path) as source:
            image = source.convert("RGB")
        problem = _validate_box(board_box, image.width, image.height)
        if problem:
            return {"error": problem}

        x, y, width, height = board_box
        crop = image.crop((x, y, x + width, y + height))
        CAPTURE_DIR.mkdir(parents=True, exist_ok=True)
        crop.save(CAPTURE_DIR / "chess_board_crop.png")

        overlay = image.copy()
        draw = ImageDraw.Draw(overlay)
        draw.rectangle((x, y, x + width, y + height), outline="#00d084", width=4)
        for index in range(1, 8):
            px = x + round(width * index / 8)
            py = y + round(height * index / 8)
            draw.line((px, y, px, y + height), fill="#00d084", width=2)
            draw.line((x, py, x + width, py), fill="#00d084", width=2)
        overlay.save(BOARD_PREVIEW)

        squares = []
        for row in range(8):
            for col in range(8):
                if orientation == "white":
                    file_index = col
                    rank = 8 - row
                else:
                    file_index = 7 - col
                    rank = row + 1
                file_name = chess.FILE_NAMES[file_index]
                square_name = f"{file_name}{rank}"
                left = x + round(width * col / 8)
                top = y + round(height * row / 8)
                right = x + round(width * (col + 1) / 8)
                bottom = y + round(height * (row + 1) / 8)
                squares.append({
                    "square": square_name,
                    "row": row,
                    "column": col,
                    "box": [left, top, right - left, bottom - top],
                    "center": [(left + right) // 2, (top + bottom) // 2],
                    "light_or_dark": "light" if (row + col) % 2 == 0 else "dark",
                })

        return {
            "ok": True,
            "board_box": list(board_box),
            "orientation": orientation,
            "square_count": len(squares),
            "squares": squares,
            "crop_path": str(CAPTURE_DIR / "chess_board_crop.png"),
            "preview_path": str(BOARD_PREVIEW),
            "piece_recognition": "not_available",
        }
    except Exception as error:
        return {"error": f"Gagal memproses papan: {error}"}


def build_fen(piece_map, turn="w", castling=None, en_passant="-",
              halfmove=0, fullmove=1):
    """Build and validate FEN from explicit square-to-piece assignments.

    piece_map example: {'a8': 'r', 'e1': 'K', 'e8': 'k'}.
    Uppercase pieces are White; lowercase pieces are Black.
    """
    if not isinstance(piece_map, dict):
        return {"error": "piece_map harus berupa dictionary kotak dan bidak."}
    if turn not in ("w", "b"):
        return {"error": "Giliran harus 'w' atau 'b'."}
    if castling is not None and (not isinstance(castling, str) or (castling != "-" and (not castling or any(char not in "KQkq" for char in castling) or len(set(castling)) != len(castling)))):
        return {"error": "Hak rokade tidak valid."}
    if en_passant != "-" and en_passant not in chess.SQUARE_NAMES:
        return {"error": "Kotak en passant tidak valid."}
    if not isinstance(halfmove, int) or halfmove < 0 or not isinstance(fullmove, int) or fullmove < 1:
        return {"error": "Counter FEN tidak valid."}

    board = chess.Board(None)
    for square_name, piece_symbol in piece_map.items():
        if square_name not in chess.SQUARE_NAMES:
            return {"error": f"Nama petak tidak valid: {square_name}"}
        if not isinstance(piece_symbol, str) or len(piece_symbol) != 1:
            return {"error": f"Kode bidak tidak valid pada {square_name}."}
        piece = chess.Piece.from_symbol(piece_symbol) if piece_symbol in "KQRBNPkqrbnp" else None
        if piece is None:
            return {"error": f"Kode bidak tidak dikenal pada {square_name}."}
        board.set_piece_at(chess.parse_square(square_name), piece)

    board.turn = chess.WHITE if turn == "w" else chess.BLACK
    if castling is None:
        rights = ""
        if board.piece_at(chess.E1) == chess.Piece(chess.KING, chess.WHITE):
            if board.piece_at(chess.H1) == chess.Piece(chess.ROOK, chess.WHITE):
                rights += "K"
            if board.piece_at(chess.A1) == chess.Piece(chess.ROOK, chess.WHITE):
                rights += "Q"
        if board.piece_at(chess.E8) == chess.Piece(chess.KING, chess.BLACK):
            if board.piece_at(chess.H8) == chess.Piece(chess.ROOK, chess.BLACK):
                rights += "k"
            if board.piece_at(chess.A8) == chess.Piece(chess.ROOK, chess.BLACK):
                rights += "q"
        castling = rights or "-"
    board.set_castling_fen(castling)
    board.ep_square = None if en_passant == "-" else chess.parse_square(en_passant)
    board.halfmove_clock = halfmove
    board.fullmove_number = fullmove
    fen = board.fen()
    if not board.is_valid():
        return {"error": "Susunan bidak menghasilkan posisi catur tidak valid.", "fen_candidate": fen}
    return {"ok": True, "fen": fen}


def create_contact_sheet(path, board_box, orientation="white", tile_size=128):
    """Create a labeled 8x8 contact sheet for manual piece verification."""
    if not isinstance(tile_size, int) or tile_size < 48 or tile_size > 512:
        return {"error": "Ukuran tile harus antara 48 dan 512 piksel."}
    result = analyze_board(path, board_box, orientation)
    if not result.get("ok"):
        return result

    try:
        from PIL import ImageDraw
        with Image.open(path) as source:
            image = source.convert("RGB")
        x, y, width, height = board_box
        board_crop = image.crop((x, y, x + width, y + height))
        cell = tile_size
        sheet = Image.new("RGB", (cell * 8, cell * 8), "white")
        draw = ImageDraw.Draw(sheet)

        for square in result["squares"]:
            left, top, square_width, square_height = square["box"]
            tile = board_crop.crop((
                left - x, top - y,
                left - x + square_width,
                top - y + square_height
            )).resize((cell, cell))
            col, row = square["column"], square["row"]
            sheet.paste(tile, (col * cell, row * cell))
            draw.rectangle(
                (col * cell, row * cell, (col + 1) * cell - 1, (row + 1) * cell - 1),
                outline=(30, 180, 110), width=2
            )
            draw.rectangle(
                (col * cell + 3, row * cell + 3, col * cell + 28, row * cell + 22),
                fill=(0, 0, 0)
            )
            draw.text((col * cell + 7, row * cell + 6), square["square"], fill="white")

        output = CAPTURE_DIR / "chess_contact_sheet.png"
        sheet.save(output)
        return {
            "ok": True,
            "path": str(output),
            "square_count": 64,
            "note": "Lembar kontak membantu pemeriksaan visual; identitas bidak belum diklasifikasikan otomatis."
        }
    except Exception as error:
        return {"error": f"Gagal membuat contact sheet: {error}"}


def analyze_image_file(path, board_box=None, orientation="white"):
    """Offline entry point: analyze a supplied screenshot without using ADB."""
    info = inspect_image(path)
    if info.get("error"):
        return info
    if board_box is None:
        return {
            "ok": True,
            "image": info,
            "next_step": "Gunakan analyze_board(path, [x, y, lebar, tinggi]) untuk membagi area papan."
        }
    return analyze_board(path, board_box, orientation)


def run(image_path=None):
    if image_path:
        result = {"path": str(image_path)}
    else:
        result = capture_screen()
    if result.get("error"):
        return "Chess Vision: " + result["error"]
    info = inspect_image(result["path"])
    if info.get("error"):
        return "Chess Vision: " + info["error"]
    return (
        "Screenshot papan catur berhasil diambil.\n"
        f"Resolusi: {info['width']} x {info['height']}\n"
        f"File: {info['path']}\n"
        "Tahap kalibrasi: area papan perlu ditentukan agar 64 petak tidak salah dibaca. "
        "Pengenalan identitas bidak belum aktif; sistem tidak akan menebak posisi bidak."
    )


if __name__ == "__main__":
    print(run())
