#!/bin/sh
# Pasang autostart NoirOS saat login Fedora (XDG autostart, KDE Plasma
# tetap fallback utuh). Tanpa sudo, hanya menulis satu file .desktop
# di folder autostart pengguna. Cabut bersih: ./cabut-autostart.sh
#
# File yang bukan buatan script ini tidak ditimpa.
# NOIROS_AUTOSTART_DIR mengganti folder tujuan (dipakai tes).
set -eu
AKAR=$(cd "$(dirname "$0")" && pwd)
TUJUAN_DIR="${NOIROS_AUTOSTART_DIR:-${XDG_CONFIG_HOME:-$HOME/.config}/autostart}"
TUJUAN="$TUJUAN_DIR/noiros.desktop"
PENANDA="X-NoirOS-Autostart=prototype-tahap-b"

if [ -f "$TUJUAN" ] && ! grep -q "^$PENANDA" "$TUJUAN"; then
  echo "Ditolak: $TUJUAN sudah ada dan bukan buatan script ini." >&2
  exit 1
fi
mkdir -p "$TUJUAN_DIR"
# Jeda 3 detik supaya sesi KDE selesai naik sebelum shell membuka.
cat > "$TUJUAN" <<EOF
[Desktop Entry]
Type=Application
Name=NoirOS Shell
Comment=Lapisan shell NoirOS di atas sesi Fedora, bisa ditutup bersih
Exec=/bin/sh -c "sleep 3; exec '$AKAR/buka-shell.sh'"
Terminal=false
X-GNOME-Autostart-enabled=true
$PENANDA
EOF
echo "Autostart terpasang: $TUJUAN"
echo "Shell terbuka 3 detik sesudah login. Cabut: ./cabut-autostart.sh"
