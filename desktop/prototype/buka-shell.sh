#!/bin/sh
# Buka shell NoirOS bila belum jalan. Dipakai autostart dan pintasan
# global KDE. Tanpa sudo, tanpa mengubah sesi Fedora.
set -eu
cd "$(dirname "$0")"
RUN="${NOIROS_CACHE:-$HOME/.cache/noiros-prototype}/run.json"
if [ -f "$RUN" ]; then
  PID=$(sed -n 's/.*"pid": *\([0-9]*\).*/\1/p' "$RUN" | head -n 1)
  if [ -n "$PID" ] && kill -0 "$PID" 2>/dev/null; then
    echo "Shell NoirOS sudah jalan (pid $PID)."
    exit 0
  fi
fi
exec ./jalankan.sh
