# Noir Freeform Fix v1.0

## Masalah
GSI NoirOS tidak mendeklarasikan fitur `android.software.freeform_window_management`
(`pm list features` kosong, tidak ada XML di /system/etc/permissions). Akibatnya
Recents tidak pernah menampilkan opsi Freeform — semua aplikasi kebuka fullscreen
dan game jatuh ke background. Setting `enable_freeform_support=1` (modul noirfreeform
v1.0) saja tidak cukup; gerbangnya adalah deklarasi fitur ini.

Diagnosis 3 Des 2026 via logcat: bukan RAM (tidak ada kill game, MemAvailable 2,1GB),
tidak pernah ada jendela freeform yang terbentuk.

## Isi modul
- `system/etc/permissions/android.software.freeform_window_management.xml`
  → Magisk me-mount file ini ke /system/etc/permissions saat boot, sehingga
  PackageManager melaporkan fitur tersebut.

## Cara pakai
1. `magisk --install-module /sdcard/Download/noirfreeform-fix-v1.0.zip`
2. Reboot.
3. Verifikasi: `adb shell pm list features | grep freeform` → harus muncul
   `feature:android.software.freeform_window_management`.
4. Tes: buka game → Recents → tap ikon aplikasi → pilih Freeform.

## Kalau masih belum muncul
Gerbang berikutnya adalah config framework `config_freeformWindowManagement`
(false di AOSP default) — perlu overlay resource framework (RRO), langkah terpisah.
