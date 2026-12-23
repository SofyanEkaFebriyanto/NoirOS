#!/bin/sh
# Ukur RAM idle dan CPU idle shell yang sedang jalan.
# Jalankan di laptop N100 saat shell terbuka dan diam (idle):
#   ./ukur.sh
# Waktu buka launcher diukur shell sendiri dan dicatat ke
# ~/.cache/noiros-prototype/ukur.jsonl, ditampilkan juga di launcher.
set -eu
exec python3 "$(dirname "$0")/ukur.py"
