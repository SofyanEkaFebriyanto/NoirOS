#!/system/bin/sh
# Noir ZRAM + SELinux enforcing: OPPO A31, 4GB RAM, GSI PE12
# - 2GB zram swap (lz4) + swappiness 100: fixes heavy apps (TikTok) getting killed
# - setenforce 1: banking apps (Bank Jago / Eversafe) flag SELinux Permissive
#   as an OS threat ("Threat.os"). Runtime writes to /sys fail from adb shell,
#   so this runs as a Magisk late_start service with full capabilities.
for i in 1 2 3 4 5 6 7 8 9 10; do
  [ -e /sys/block/zram0/disksize ] && break
  sleep 2
done
if [ -e /sys/block/zram0/disksize ]; then
  if [ "$(cat /sys/block/zram0/disksize)" = "0" ]; then
    echo lz4 > /sys/block/zram0/comp_algorithm
    echo 2147483648 > /sys/block/zram0/disksize
    mkswap /dev/block/zram0
    swapon /dev/block/zram0
  fi
  echo 100 > /proc/sys/vm/swappiness
fi
setenforce 1
