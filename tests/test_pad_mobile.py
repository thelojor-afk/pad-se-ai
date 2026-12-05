import json
import tempfile
import unittest
from pathlib import Path

from core.pad_mobile import respond


class PadMobileTests(unittest.TestCase):
    def test_offline_greeting_and_persistent_history(self):
        with tempfile.TemporaryDirectory() as directory:
            answer = respond("halo", directory)
            self.assertIn("Pad SE AI", answer)

            memory = Path(directory) / "pad_se_ai" / "conversations.json"
            history = json.loads(memory.read_text(encoding="utf-8"))
            self.assertEqual([item["role"] for item in history], ["user", "assistant"])

    def test_unknown_question_returns_honest_offline_fallback(self):
        with tempfile.TemporaryDirectory() as directory:
            answer = respond("jelaskan teori kuantum secara lengkap", directory)
            self.assertIn("AI online", answer)


if __name__ == "__main__":
    unittest.main()
