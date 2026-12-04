import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from skills.chess_vision_backend import (
    DEFAULT_LABEL_MAP,
    LABEL_TO_FEN,
    backend_status,
)


class ChessVisionBackendTests(unittest.TestCase):
    def test_label_map_has_all_thirteen_classes(self):
        self.assertEqual(len(DEFAULT_LABEL_MAP), 13)
        self.assertEqual(set(DEFAULT_LABEL_MAP), set(LABEL_TO_FEN))

    def test_fen_piece_mapping(self):
        self.assertEqual(LABEL_TO_FEN["wK"], "K")
        self.assertEqual(LABEL_TO_FEN["bK"], "k")
        self.assertEqual(LABEL_TO_FEN["Empty"], "")

    def test_backend_status_is_safe_without_optional_runtime(self):
        status = backend_status()
        self.assertIn("opencv", status)
        self.assertIn("numpy", status)
        self.assertIn("onnxruntime", status)
        self.assertIn("model_found", status)
        self.assertIn("ok", status)


if __name__ == "__main__":
    unittest.main(verbosity=2)
