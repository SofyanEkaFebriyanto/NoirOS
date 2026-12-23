#!/bin/sh
# Satu perintah jalan: ./jalankan.sh
# Tanpa sudo, tanpa autostart, tanpa mengubah sesi Fedora.
# Keluar: tombol Keluar di top bar, atau Ctrl+Q di dalam shell.
set -eu
cd "$(dirname "$0")"
exec python3 server.py --buka-browser
