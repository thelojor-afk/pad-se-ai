import re
from datetime import datetime


def _normalize(message):
    text = message.lower().strip()
    text = re.sub(r"[^\\w\\s]", " ", text, flags=re.UNICODE)
    return " ".join(text.split())


def _last_assistant_message(history):
    for item in reversed(history or []):
        if item.get("role") == "assistant":
            content = item.get("content", "")
            if isinstance(content, str) and content.strip():
                return content.strip()
    return None


def reply_offline(message, now=None, history=None):
    """Small Indonesian offline dialogue helper; returns None when unsupported."""
    text = _normalize(message)
    current = now or datetime.now()

    if not text:
        return None

    greetings = {"halo", "hai", "hello", "hei", "assalamualaikum", "assalamu alaikum"}
    if text in greetings or text.startswith(("halo ", "hai ", "assalamualaikum ")):
        return "Waalaikumsalam. Halo! Saya Pad SE AI. Ada yang ingin kamu bicarakan?"

    if any(phrase in text for phrase in ("terima kasih", "makasih", "thanks", "thank you")):
        return "Sama-sama. Senang bisa membantu."

    if text in {"apa kabar", "bagaimana kabarmu", "gimana kabarmu", "kamu apa kabar"}:
        return "Saya siap membantu dan menemani percakapan. Kamu sendiri bagaimana?"

    if text in {"siapa kamu", "kamu siapa", "namamu siapa", "siapa nama kamu"}:
        return "Saya Pad SE AI, asisten pribadi yang sedang dikembangkan untuk tablet Android."

    if text in {"apa yang bisa kamu lakukan", "kamu bisa apa", "apa kemampuanmu", "bisa bantu apa"}:
        return (
            "Saat ini saya bisa menangani beberapa perintah lokal, seperti membaca waktu, "
            "membantu navigasi dan membaca konteks layar melalui skill yang tersedia. "
            "Percakapan offline saya masih dasar; untuk pertanyaan luas, AI online diperlukan."
        )

    if text in {"jam berapa", "sekarang jam berapa", "waktu sekarang"}:
        return "Sekarang pukul " + current.strftime("%H:%M") + " waktu perangkat."

    if text in {"tanggal berapa", "hari ini tanggal berapa", "sekarang tanggal berapa"}:
        return "Tanggal perangkat: " + current.strftime("%d-%m-%Y") + "."

    if text in {"selamat pagi", "pagi"}:
        return "Selamat pagi. Semoga harimu berjalan lancar."
    if text in {"selamat siang", "siang"}:
        return "Selamat siang. Ada yang bisa saya bantu?"
    if text in {"selamat sore", "sore"}:
        return "Selamat sore. Mau membahas sesuatu?"
    if text in {"selamat malam", "malam"}:
        return "Selamat malam. Saya siap membantu."

    if text in {"dadah", "sampai jumpa", "sampai nanti", "bye"}:
        return "Sampai jumpa. Saya siap membantu saat kamu kembali."

    previous = _last_assistant_message(history)
    if previous:
        if text in {"ulangi", "ulang", "ulangi jawaban", "coba ulangi"}:
            return previous
        if text in {"ringkas", "singkatnya", "buat lebih singkat", "ringkas jawaban"}:
            return previous if len(previous) <= 180 else previous[:177].rsplit(" ", 1)[0] + "..."
        if text in {"jelaskan lebih lanjut", "jelaskan lagi", "lebih detail", "perjelas"}:
            return (
                "Jawaban sebelumnya: " + previous +
                "\\n\\nMode offline saya belum memiliki pengetahuan cukup untuk memperluas "
                "topik itu dengan akurat. Hubungkan AI online agar saya bisa menjelaskannya lebih jauh."
            )
        if text in {"beri contoh", "contohnya", "kasih contoh", "contoh dong"}:
            return (
                "Saya memahami kamu meminta contoh dari jawaban sebelumnya: " + previous +
                "\\nNamun, saya perlu AI online untuk membuat contoh yang relevan tanpa mengarang."
            )
        if text in {"kenapa", "mengapa", "kok bisa", "alasannya apa"}:
            return (
                "Pertanyaanmu merujuk pada jawaban saya sebelumnya: " + previous +
                "\\nSaya belum dapat memastikan alasannya secara offline. AI online diperlukan "
                "untuk penjelasan yang lebih akurat."
            )

    return None
