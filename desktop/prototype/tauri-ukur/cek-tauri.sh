#!/bin/sh
# Cek kesiapan membangun pembanding Tauri WebKitGTK di mesin ini.
# Hanya membaca, tidak memasang apa pun, tanpa sudo. Jalankan di
# laptop N100 untuk tahu apakah jalur ukur Tauri bisa dibangun di sana.
set -u
GAGAL=0
cek() {
  if command -v "$1" >/dev/null 2>&1; then
    echo "ADA     $1: $(command -v "$1")"
  else
    echo "TIDAK   $1 belum ditemukan"
    GAGAL=1
  fi
}
cek cargo
cek rustc
cek pkg-config
for paket in gtk+-3.0 webkit2gtk-4.1; do
  if pkg-config --exists "$paket" 2>/dev/null; then
    echo "ADA     $paket: $(pkg-config --modversion "$paket")"
  else
    echo "TIDAK   $paket belum ditemukan pkg-config"
    GAGAL=1
  fi
done
if [ "$GAGAL" -eq 0 ]; then
  echo "Siap bangun pembanding Tauri. Protokol ukur ada di KEPUTUSAN-TEKNOLOGI.md."
else
  echo "Belum siap. Di Fedora paket pengembangnya biasanya:"
  echo "  sudo dnf install cargo rust gtk3-devel webkit2gtk4.1-devel"
  echo "Memasang paket adalah keputusan Sofyan, script ini tidak memasangnya."
fi
exit "$GAGAL"
