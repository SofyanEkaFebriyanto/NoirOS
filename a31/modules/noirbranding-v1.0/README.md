# NoirOS Branding v1.0

Magisk module buat HP Sofyan (OPPO A31, NoirOS 12.1 GSI).

## Masalah yang diselesaikan
`/system/build.prop` di image NoirOS sudah berisi `ro.product.system.model=NoirOS A31`
dan brand Noir, tapi saat boot Android menimpa nilai itu dengan nilai vendor
(`CPH2015` / `OPPO`), jadi About phone tetap menampilkan OPPO CPH2015.
Flash ulang image yang sama tidak mengubahnya — perbaikannya butuh ubah vendor.

Modul ini menyelesaikan dari sisi lain: Magisk menerapkan `system.prop` lewat
`resetprop` saat boot (post-fs-data), menimpa nilai vendor SETELAH init
membacanya. Hasilnya About phone menampilkan **NoirOS A31**.

## Yang diubah (display saja)
- `ro.product.model` → `NoirOS A31`
- `ro.product.brand` → `Noir`
- `ro.product.manufacturer` → `Noir`
- `ro.product.name` → `NoirOS_A31`

## Yang TIDAK diubah
- `ro.build.fingerprint` — sengaja TIDAK disentuh (GMS / Play Integrity
  bergantung padanya).
- `ro.product.device` — tetap `OP4C7D` (codename).

## Catatan / risiko
- Kalau PlayIntegrityFork sedang aktif (lewat Zygisk Next), modul ini bisa
  menimpa nilai model/brand yang di-spoof PIFork, karena urutan load modul.
  Kalau setelah install ada aplikasi (banking / Play Store) yang tiba-tiba
  komplain soal sertifikasi perangkat, modul ini tersangka pertama:
  hapus saja modulnya (lihat bawah), reboot, dan cek lagi.
- Modul ini murni ganti tampilan identitas. Tidak menyentuh audio, ZRAM,
  atau root hiding.

## Install (butuh persetujuan Sofyan, per aturan phone surgery)
1. Copy zip ke HP: `/sdcard/Download/noirbranding-v1.0.zip`
2. `adb shell su -c "magisk --install-module /sdcard/Download/noirbranding-v1.0.zip"`
3. Reboot HP.
4. Verifikasi: `adb shell getprop ro.product.model` → `NoirOS A31`,
   dan cek Settings → About phone.

## Hapus
- Via aplikasi Magisk → Modules → hapus `NoirOS Branding`, reboot. Atau:
  `adb shell su -c "rm -rf /data/adb/modules/noirbranding"` lalu reboot.

## File
- `module.prop` — identitas modul
- `system.prop` — properti yang di-override saat boot
- `customize.sh` — pesan saat install
