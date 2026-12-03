import re

COMMANDS = {
    "screen_context": [
        "pahami layar",
        "baca konteks layar",
        "apa yang ada di layar",
        "aplikasi aktif",
        "aplikasi yang terbuka",
        "lihat kondisi layar",
        "tolong lihat apa yang sedang saya buka",
        "lihat aplikasi yang sedang saya gunakan",
        "coba pahami tampilan ini",
        "jelaskan tampilan layar",
        "apa yang sedang saya buka",
        "sedang berada di aplikasi apa",
    ],
    "screen_reader": [
        "baca layar",
        "bacakan layar",
        "lihat tulisan di layar",
        "baca isi layar",
        "coba bacakan tulisan ini",
        "tolong bacakan isi halaman",
        "bacakan semua tulisan",
        "apa tulisan di layar",
        "tolong baca tampilan ini",
    ],
    "swipe_up": [
        "geser ke atas",
        "scroll ke atas",
        "gulir ke atas",
        "naikkan halaman",
        "gulir halaman ke atas",
        "naikkan tampilan sedikit",
        "naikkan halaman sedikit",
        "pindah ke bagian atas",
        "geser tampilan ke atas",
        "lihat bagian atas halaman",
    ],
    "swipe_down": [
        "geser ke bawah",
        "scroll ke bawah",
        "gulir ke bawah",
        "turunkan halaman",
        "gulir halaman ke bawah",
        "turunkan tampilan sedikit",
        "turunkan halaman sedikit",
        "pindah ke bagian bawah",
        "geser tampilan ke bawah",
        "lihat bagian bawah halaman",
    ],
    "swipe_left": [
        "geser ke kiri",
        "swipe ke kiri",
    ],
    "swipe_right": [
        "geser ke kanan",
        "swipe ke kanan",
    ],

    "nav_back": [
        "kembali", "tekan tombol kembali",
        "halaman sebelumnya", "balik ke halaman sebelumnya",
        "tolong balik ke halaman tadi",
        "kembali ke halaman tadi",
        "pergi ke halaman sebelumnya",
        "mundur satu halaman",
    ],
    "nav_home": [
        "ke beranda", "kembali ke beranda",
        "buka layar utama", "pergi ke home",
        "kembali ke home",
    ],
    "nav_recent": [
        "aplikasi terbaru", "tampilkan aplikasi terbaru",
        "buka aplikasi terakhir", "recent apps",
        "lihat aplikasi yang berjalan",
        "tunjukkan aplikasi yang berjalan",
        "lihat aplikasi yang sedang berjalan",
        "aplikasi apa saja yang terbuka",
        "tampilkan daftar aplikasi aktif",
    ],
    "nav_notifications": [
        "buka notifikasi", "tampilkan notifikasi",
        "buka panel notifikasi", "lihat pemberitahuan",
    ],
}

def normalize(text):
    text = text.lower().strip()
    text = re.sub(r"[^\w\s]", " ", text)
    return " ".join(text.split())

def understand_command(message):
    text = normalize(message)

    for command, phrases in COMMANDS.items():
        for phrase in phrases:
            if normalize(phrase) in text:
                return {
                    "command": command,
                    "recognized": True,
                    "original": message,
                }

    return {
        "command": None,
        "recognized": False,
        "original": message,
    }
