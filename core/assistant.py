from datetime import datetime
from core.ai_gateway import get_status, chat_completion
from core.memory import load_history, save_message
from core.skill_manager import run_skill
from core.command_router import understand_command
from skills.target_memory import get_last_target
from core.offline_conversation import reply_offline



def resolve_followup_command(message):
    text = message.lower().strip()

    followups = {
        "baca lagi",
        "bacakan lagi",
        "tolong baca lagi",
        "ulangi pembacaan",
        "baca seperti tadi",
        "lihat lagi seperti tadi",
        "pahami lagi seperti tadi",
    }

    if text not in followups:
        return None

    history = load_history()

    # Cari pesan pengguna terakhir sebelum perintah sekarang.
    skipped_current = False

    for item in reversed(history):
        if item.get("role") != "user":
            continue

        previous_message = item.get("content", "").strip()

        if not skipped_current and previous_message == message.strip():
            skipped_current = True
            continue

        if not previous_message:
            continue

        previous_command = understand_command(
            previous_message
        ).get("command")

        # Hanya ulangi jika perintah pengguna terakhir
        # memang membaca atau memahami layar.
        if previous_command in ("screen_reader", "screen_context"):
            return previous_command

        return None

    return None


def respond(message):
    # Pemahaman variasi perintah bahasa alami
    understood = understand_command(message)
    command = understood.get("command")

    if command is None:
        command = resolve_followup_command(message)

    if command == "screen_context":
        return run_skill("screen_context")

    if command == "screen_reader":
        return run_skill("screen_reader")

    swipe_directions = {
        "swipe_up": "atas",
        "swipe_down": "bawah",
        "swipe_left": "kiri",
        "swipe_right": "kanan",
    }

    if command in swipe_directions:
        return run_skill("smart_swipe", swipe_directions[command])

    navigation_commands = {
        "nav_back": "back",
        "nav_home": "home",
        "nav_recent": "recent",
        "nav_notifications": "notifications",
    }

    if command in navigation_commands:
        return run_skill(
            "smart_navigation",
            navigation_commands[command]
        )


    text = message.lower().strip()

    # Rujukan ke target terakhir yang berhasil diketuk.
    reference_commands = {
        "ketuk itu", "tap itu", "tekan itu", "pilih itu",
        "ketuk tombol tadi", "ketuk menu tadi",
        "tap tombol tadi", "buka menu tadi",
        "ketuk target tadi", "tolong ketuk itu",
        "tolong pilih itu",
    }

    if text in reference_commands:
        previous_target = get_last_target()
        if not previous_target:
            return "Belum ada target sebelumnya yang berhasil diketuk."
        return run_skill("smart_tap", previous_target)

    # Navigasi Android
    if any(word in text for word in [
        "smart navigation", "navigasi layar",
        "navigasi android"
    ]):
        return run_skill("smart_navigation")

    # Mengelola nama aplikasi
    if any(word in text for word in [
        "kelola nama aplikasi",
        "ubah nama aplikasi",
        "daftarkan nama aplikasi",
        "pengelola nama aplikasi"
    ]):
        return run_skill("app_name_manager")

    # Membuka aplikasi langsung berdasarkan nama
    prefixes = (
        "tolong jalankan aplikasi ",
        "tolong buka aplikasi ",
        "jalankan aplikasi ",
        "buka aplikasi ",
        "tolong jalankan ",
        "tolong buka ",
        "bukakan ",
        "jalankan ",
        "buka ",
    )

    for prefix in prefixes:
        if text.startswith(prefix):
            app_name = text[len(prefix):].strip()
            if app_name and app_name not in ["aplikasi", "app"]:
                return run_skill("app_launcher", app_name)

    # Membuka aplikasi Android
    if any(word in text for word in [
        "app launcher", "buka aplikasi",
        "jalankan aplikasi", "cari aplikasi"
    ]):
        return run_skill("app_launcher")

    # Memahami konteks layar
    if any(word in text for word in [
        "konteks layar",
        "analisis konteks",
        "aplikasi yang terbuka",
        "aplikasi yang sedang terbuka",
        "pahami layar", "apa yang ada di layar",
        "baca konteks layar", "aplikasi aktif"
    ]):
        return run_skill("screen_context")

    # Membaca layar
    if text in ["baca layar", "lihat layar", "baca screen"]:
        return run_skill("screen_reader")

    # Pencarian objek berdasarkan zona layar (tanpa melakukan tap).
    zone_suffixes = {
        " di bagian atas layar": "atas",
        " pada bagian atas layar": "atas",
        " di bagian atas": "atas",
        " pada bagian atas": "atas",
        " di atas layar": "atas",
        " di atas": "atas",
        " di bagian tengah layar": "tengah",
        " pada bagian tengah layar": "tengah",
        " di bagian tengah": "tengah",
        " pada bagian tengah": "tengah",
        " di tengah layar": "tengah",
        " di tengah": "tengah",
        " di bagian bawah layar": "bawah",
        " pada bagian bawah layar": "bawah",
        " di bagian bawah": "bawah",
        " pada bagian bawah": "bawah",
        " di bawah layar": "bawah",
        " di bawah": "bawah",
    }

    zone_query = text
    selected_zone = None

    for suffix, zone in zone_suffixes.items():
        if zone_query.endswith(suffix):
            selected_zone = zone
            zone_query = zone_query[:-len(suffix)].strip()
            break

    if selected_zone:
        for prefix in (
            "cari tombol ", "temukan tombol ",
            "cari menu ", "temukan menu ",
            "cari ", "temukan ",
        ):
            if zone_query.startswith(prefix):
                zone_query = zone_query[len(prefix):].strip()
                break

        if zone_query in (
            "apa saja yang ada",
            "apa yang ada",
            "tampilkan objek",
            "lihat objek",
            "daftar objek",
            "objek",
            "semua objek",
        ):
            return run_skill("target_locator", "", selected_zone)

        if zone_query:
            return run_skill("target_locator", zone_query, selected_zone)

    if text in (
        "apa saja yang ada di layar",
        "tampilkan semua objek layar",
        "lihat semua objek layar",
    ):
        return run_skill("target_locator", "", None)

    # Pencarian dan ketukan target berdasarkan perintah langsung
    for prefix in (
        "cari tombol ",
        "temukan tombol ",
        "cari menu ",
        "temukan menu ",
        "ketuk tombol ",
        "ketuk menu ",
        "ketuk ",
        "tap tombol ",
        "tap ",
    ):
        if text.startswith(prefix):
            target = text[len(prefix):].strip()
            if target:
                return run_skill("smart_tap", target)

    # Mencari dan mengetuk target dengan persetujuan
    if any(word in text for word in [
        "smart tap", "ketuk layar", "tap layar",
        "tekan tombol", "ketuk tombol"
    ]):
        return run_skill("smart_tap")

    # Perintah geser langsung berdasarkan arah
    swipe_commands = {
        "geser ke atas": "atas",
        "geser ke bawah": "bawah",
        "geser ke kiri": "kiri",
        "geser ke kanan": "kanan",
        "scroll ke atas": "atas",
        "scroll ke bawah": "bawah",
        "gulir ke atas": "atas",
        "gulir ke bawah": "bawah",
        "swipe ke atas": "atas",
        "swipe ke bawah": "bawah",
        "geser atas": "atas",
        "geser bawah": "bawah",
    }

    for phrase, direction in swipe_commands.items():
        if phrase in text:
            return run_skill("smart_swipe", direction)

    # Menggeser layar dengan persetujuan
    if any(word in text for word in [
        "smart swipe", "geser layar", "scroll layar",
        "gulir layar"
    ]):
        return run_skill("smart_swipe")

    if any(word in text for word in ["halo", "hai", "hello"]):
        return "Halo! Saya Pad SE AI. Ada yang bisa saya bantu?"

    if "nama" in text:
        return "Nama saya Pad SE AI, asisten pribadi di Redmi Pad SE."

    if "waktu" in text or "jam" in text:
        return "Waktu perangkat: " + datetime.now().strftime("%H:%M:%S")

    if "status ai" in text or "status gateway" in text:
        status = get_status()
        return (
            f"Provider: {status['provider']}\n"
            f"Model: {status['model'] or 'Belum dipilih'}\n"
            f"API Key: {'Tersedia' if status['api_key_ready'] else 'Belum disetel'}\n"
            f"Status: {'Siap' if status['ready'] else 'Belum siap'}"
        )

    if "kemampuan" in text:
        return (
            "Kemampuan Pad SE AI:\n"
            "- Percakapan lokal dan memori\n"
            "- AI Gateway\n"
            "- Screenshot Android melalui ADB\n"
            "- OCR Indonesia dan Inggris\n"
            "- Analisis elemen dan koordinat layar\n"
            "- Target Matcher dan Target Verifier\n"
            "- Smart Tap dengan persetujuan\n"
            "- Smart Swipe dengan persetujuan\n"
            "- Skill Manager"
        )

    status = get_status()

    if status["ready"]:
        history = load_history()
        messages = [{
            "role": "system",
            "content": (
                "Kamu adalah Pad SE AI, asisten pribadi pada tablet Android pengguna. "
                "Gunakan bahasa yang sama dengan pengguna; utamakan bahasa Indonesia yang alami, "
                "hangat, ringkas, dan mudah dipahami. "
                "Pahami konteks dari riwayat percakapan yang diberikan dan jangan meminta "
                "pengguna mengulang informasi yang sudah tersedia. "
                "Jawab tepat pada pertanyaan dan tujuan pengguna; jangan mengalihkan topik, "
                "membuat tema atau cerita yang tidak diminta, atau mengarang kemampuan perangkat. "
                "Bedakan kemampuan yang benar-benar tersedia dari rencana atau saran. "
                "Jangan mengaku telah melakukan tindakan pada tablet jika alat tidak melaporkan "
                "keberhasilan. Jika permintaan tidak jelas, ajukan satu pertanyaan singkat. "
                "Untuk instruksi perangkat yang berisiko, jelaskan tindakan dan minta persetujuan "
                "sebelum melanjutkan. Jika tidak tahu atau tidak memiliki data terbaru, katakan "
                "secara jujur. Berikan langkah praktis dan prioritaskan keselamatan serta privasi."
            )
        }]

        # Bridge dan mode terminal menyimpan pesan pengguna sebelum
        # memanggil respond(). Jangan kirim pesan yang sama dua kali ke model.
        recent_history = history[-12:]
        if (
            recent_history
            and recent_history[-1].get("role") == "user"
            and recent_history[-1].get("content", "").strip() == message.strip()
        ):
            recent_history = recent_history[:-1]

        for item in recent_history:
            if item.get("role") in ("user", "assistant"):
                messages.append({
                    "role": item["role"],
                    "content": item.get("content", "")
                })

        messages.append({"role": "user", "content": message})
        return chat_completion(messages)

    offline_reply = reply_offline(message, history=load_history())
    if offline_reply is not None:
        return offline_reply

    return (
        "Saya belum bisa menjawab pertanyaan itu secara offline. "
        "Hubungkan AI online untuk percakapan dan pengetahuan yang lebih luas."
    )


def chat():
    print("\nPAD SE AI — MODE PERCAKAPAN")
    print("Ketik 'keluar' untuk berhenti.")
    print("Memori percakapan lokal aktif.")

    while True:
        message = input("\nKamu: ").strip()

        if message.lower() == "keluar":
            break

        if message:
            save_message("user", message)
            answer = respond(message)
            print("Pad SE AI:", answer)
            save_message("assistant", answer)
