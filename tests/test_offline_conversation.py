import unittest
from datetime import datetime

from core.offline_conversation import reply_offline


class OfflineConversationTests(unittest.TestCase):
    def test_greeting(self):
        self.assertIn("Pad SE AI", reply_offline("Halo!"))

    def test_thanks(self):
        self.assertIn("Sama-sama", reply_offline("Terima kasih"))

    def test_identity(self):
        self.assertIn("asisten pribadi", reply_offline("Kamu siapa"))

    def test_time_uses_supplied_clock(self):
        fixed = datetime(2026, 12, 5, 11, 37)
        self.assertEqual(
            reply_offline("Sekarang jam berapa?", now=fixed),
            "Sekarang pukul 11:37 waktu perangkat."
        )

    def test_unknown_question_is_not_fabricated(self):
        self.assertIsNone(reply_offline("Jelaskan teori relativitas"))

    def test_empty_message(self):
        self.assertIsNone(reply_offline("   "))


if __name__ == "__main__":
    unittest.main()
