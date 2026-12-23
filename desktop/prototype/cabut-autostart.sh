#!/bin/sh
# Cabut autostart NoirOS satu langkah. Hanya menghapus file buatan
# pasang-autostart.sh, file lain tidak disentuh. KDE Plasma tidak
# berubah sama sekali, login berikutnya kembali seperti semula.
set -eu
TUJUAN_DIR="${NOIROS_AUTOSTART_DIR:-${XDG_CONFIG_HOME:-$HOME/.config}/autostart}"
TUJUAN="$TUJUAN_DIR/noiros.desktop"
PENANDA="X-NoirOS-Autostart=prototype-tahap-b"

if [ ! -f "$TUJUAN" ]; then
  echo "Autostart NoirOS tidak terpasang, tidak ada yang dicabut."
  exit 0
fi
if ! grep -q "^$PENANDA" "$TUJUAN"; then
  echo "Ditolak: $TUJUAN bukan buatan pasang-autostart.sh, tidak dihapus." >&2
  exit 1
fi
rm "$TUJUAN"
echo "Autostart NoirOS dicabut: $TUJUAN"
