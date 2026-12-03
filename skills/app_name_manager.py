from skills.app_catalog import get_app_catalog
from skills.app_names import get_app_name, save_app_name


def run():
    catalog = get_app_catalog()

    if "error" in catalog:
        return "Gagal membaca katalog: " + catalog["error"]

    apps = catalog["apps"]

    print("\n=== PENGELOLA NAMA APLIKASI ===")
    print("Total aplikasi:", len(apps))

    keyword = input("Cari nama paket aplikasi: ").strip().lower()

    if not keyword:
        return "Pencarian dibatalkan."

    matches = [
        package for package in apps
        if keyword in package.lower()
        or keyword in get_app_name(package).lower()
    ]

    if not matches:
        return "Aplikasi tidak ditemukan."

    matches = matches[:30]

    for index, package in enumerate(matches, 1):
        print(f"{index}. {get_app_name(package)}")
        print("   Paket:", package)

    try:
        choice = int(input("\nPilih nomor (0 batal): "))
    except ValueError:
        return "Pilihan tidak valid."

    if choice == 0:
        return "Dibatalkan."

    if not 1 <= choice <= len(matches):
        return "Nomor tidak tersedia."

    package = matches[choice - 1]

    print("\nNama sekarang:", get_app_name(package))
    new_name = input("Masukkan nama aplikasi yang benar: ").strip()

    if not new_name:
        return "Nama tidak boleh kosong."

    if not save_app_name(package, new_name):
        return "Gagal menyimpan nama."

    return f"Nama {package} berhasil disimpan sebagai {new_name}."


if __name__ == "__main__":
    print(run())
