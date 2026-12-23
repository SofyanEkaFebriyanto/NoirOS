#!/system/bin/sh
# Noir Freeform v1.0 — runs at every boot (late_start)
# Enable Android freeform windows + force activities resizable
# so any app can be opened as a floating window.
MODDIR=${0%/*}
until settings get global enable_freeform_support >/dev/null 2>&1; do
  sleep 2
done
settings put global enable_freeform_support 1
settings put global force_resizable_activities 1
