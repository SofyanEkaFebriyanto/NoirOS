# Noir Freeform v1.0

Magisk module buat HP Sofyan (OPPO A31, NoirOS 12.1 GSI).

## Masalah yang diselesaikan
GSI PixelExperience tidak menyalakan floating window (freeform) secara default,
padahal Android 12 mendukungnya. Modul ini menyalakannya di setiap boot.

## Yang dilakukan modul
`service.sh` (late_start, tiap boot) menjalankan:
- `settings put global enable_freeform_support 1`
- `settings put global force_resizable_activities 1`

Tidak mengubah file sistem apa pun. Tidak menyentuh fingerprint / Play Integrity.

## Cara pakai floating window (setelah install + reboot)
1. Buka aplikasi yang mau dijadiin jendela melayang.
2. Buka Recents (tombol kotak / swipe up + tahan).
3. Tap ikon aplikasi di atas kartu preview-nya.
4. Pilih **Freeform** — aplikasi jadi jendela melayang yang bisa di-drag,
   di-resize, dan ditumpuk di atas aplikasi lain (mis. YouTube / WhatsApp
   melayang sambil main game).
5. Kalau opsi Freeform tidak muncul di suatu aplikasi, itu karena aplikasinya
   menyatakan tidak resizable — `force_resizable_activities` di modul ini
   memaksa sebagian besar aplikasi tetap bisa.

## Catatan / risiko
- Kalau setelah install Freeform tetap tidak muncul, berarti GSI ini mematikan
  freeform di level config sistem, bukan cuma setting. Jalur lanjutannya
  adalah runtime resource overlay (RRO) — kabari Noir, nanti dibuatkan.
- Beberapa aplikasi (terutama game fullscreen seperti Genshin) tidak cocok
  dijalankan dalam freeform; floating window paling berguna untuk aplikasi
  pendamping (chat, browser, video) di atas game.

## Install (butuh persetujuan Sofyan, per aturan phone surgery)
1. Copy zip ke HP: `/sdcard/Download/noirfreeform-v1.0.zip`
2. `adb shell su -c "magisk --install-module /sdcard/Download/noirfreeform-v1.0.zip"`
3. Reboot HP.
4. Verifikasi: `adb shell settings get global enable_freeform_support` → `1`.

## Hapus
- Via aplikasi Magisk → Modules → hapus `Noir Freeform`, reboot. Atau:
  `adb shell su -c "rm -rf /data/adb/modules/noirfreeform"` lalu reboot.

## File
- `module.prop` — identitas modul
- `service.sh` — nyalain freeform tiap boot
- `customize.sh` — pesan saat install
