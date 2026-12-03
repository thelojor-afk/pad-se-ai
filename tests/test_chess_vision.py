import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import chess
from PIL import Image, ImageDraw

from skills.chess_vision import (
    analyze_board,
    analyze_image_file,
    build_fen,
    create_contact_sheet,
)


class ChessVisionOfflineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.image_path = Path(self.temp.name) / "board.png"
        image = Image.new("RGB", (640, 640), "white")
        draw = ImageDraw.Draw(image)
        for row in range(8):
            for col in range(8):
                if (row + col) % 2:
                    draw.rectangle(
                        (col * 80, row * 80, col * 80 + 79, row * 80 + 79),
                        fill=(110, 110, 110),
                    )
        image.save(self.image_path)

    def tearDown(self):
        self.temp.cleanup()

    def test_board_has_64_squares(self):
        result = analyze_board(self.image_path, [0, 0, 640, 640])
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["square_count"], 64)
        self.assertEqual(result["squares"][0]["square"], "a8")
        self.assertEqual(result["squares"][-1]["square"], "h1")

    def test_black_orientation(self):
        result = analyze_board(
            self.image_path, [0, 0, 640, 640], orientation="black"
        )
        self.assertEqual(result["squares"][0]["square"], "h1")
        self.assertEqual(result["squares"][-1]["square"], "a8")

    def test_start_position_fen_infers_castling(self):
        board = chess.Board()
        piece_map = {
            chess.square_name(square): piece.symbol()
            for square, piece in board.piece_map().items()
        }
        result = build_fen(piece_map)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["fen"], board.fen())

    def test_contact_sheet(self):
        result = create_contact_sheet(
            self.image_path, [0, 0, 640, 640], tile_size=64
        )
        self.assertTrue(result["ok"], result)
        self.assertTrue(Path(result["path"]).is_file())
        self.assertEqual(result["square_count"], 64)

    def test_offline_image_inspection(self):
        result = analyze_image_file(self.image_path)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["image"]["width"], 640)

    def test_rejects_out_of_bounds_board(self):
        result = analyze_board(self.image_path, [10, 10, 640, 640])
        self.assertIn("error", result)


if __name__ == "__main__":
    unittest.main(verbosity=2)
