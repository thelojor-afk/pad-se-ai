#!/data/data/com.termux/files/usr/bin/bash
# Pad SE AI - safe, non-root performance diagnostics for Redmi Pad SE
set -Eeuo pipefail

APP_DIR="${HOME}/.local/share/pad-se-ai"
REPORT_DIR="${HOME}/pad-se-ai/reports"
mkdir -p "$APP_DIR" "$REPORT_DIR"
STAMP="$(date +%Y%m%d-%H%M%S)"
REPORT="$REPORT_DIR/performance-$STAMP.txt"

section() { printf '\n===== %s =====\n' "$1"; }
run() {
  printf '\n$'
  printf ' %q' "$@"
  printf '\n'
  "$@" 2>&1 || true
}

{
  echo "Pad SE AI - laporan performa (non-root)"
  echo "Waktu: $(date)"
  section "Perangkat"
  run getprop ro.product.manufacturer
  run getprop ro.product.model
  run getprop ro.build.version.release
  run getprop ro.build.version.sdk
  run getprop ro.build.display.id

  section "Memori"
  if command -v free >/dev/null 2>&1; then run free -h; fi
  if [ -r /proc/meminfo ]; then
    grep -E '^(MemTotal|MemAvailable|SwapTotal|SwapFree):' /proc/meminfo || true
  fi

  section "Penyimpanan"
  run df -h "$HOME" /data

  section "Baterai dan suhu"
  run dumpsys battery
  if command -v termux-battery-status >/dev/null 2>&1; then
    run termux-battery-status
  fi

  section "Beban CPU"
  if [ -r /proc/loadavg ]; then cat /proc/loadavg; fi
  if [ -r /proc/stat ]; then head -n 5 /proc/stat; fi

  section "Aplikasi Termux"
  run termux-info
} | tee "$REPORT"

echo
echo "Laporan tersimpan: $REPORT"
echo
echo "Optimasi aman tanpa root:"
echo "1. Pengaturan > Tentang tablet > ketuk Nomor versi 7 kali (aktifkan Opsi pengembang)."
echo "2. Opsi pengembang > Skala animasi jendela, transisi, dan animator: pilih 0,5x."
echo "3. Pengaturan > Baterai: nonaktifkan pembatasan hanya untuk aplikasi penting yang memang perlu berjalan."
echo "4. Sisakan ruang penyimpanan kosong sekitar 15-20%."
echo "5. Hindari aplikasi 'RAM booster' dan task killer; Android mengelola RAM sendiri."
echo
echo "Tidak ada governor CPU, kernel, partisi, atau aplikasi sistem yang diubah."
