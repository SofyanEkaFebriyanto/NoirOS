# Noir Freeform RRO v1.0

Runtime Resource Overlay (RRO) untuk framework Android di NoirOS.

## Masalah yang diperbaiki

Modul `noirfreeform` + `noirfreeform-fix` sudah menyalakan setting dan
mendeklarasikan fitur `android.software.freeform_window_management`, tapi
opsi Freeform tetap tidak muncul di Recents. Diagnosis 3 Des 2026:
`config_freeformWindowManagement` di `framework-res.apk` GSI ini = **false**.

## Isi modul

- `system/product/overlay/NoirFreeformConfig/NoirFreeformConfig.apk` — overlay
  statis untuk package `android`, menimpa
  `bool/config_freeformWindowManagement` menjadi `true`.
- APK di-sign dengan key debug Noir (bukan platform key). Overlay di
  `/system/product/overlay` dipercaya berdasarkan lokasinya, jadi signature
  platform tidak dibutuhkan.

## Verifikasi setelah reboot

- `cmd overlay list --user 0 android` — overlay harus terdaftar dan aktif.
- `pm list features | grep freeform` — fitur tetap terdeklarasi.
- Recents → tap ikon aplikasi → opsi Freeform muncul.

## Catatan

Kalau opsi Freeform tetap tidak muncul setelah modul ini, gerbangnya ada di
SystemUI/Launcher (Quickstep) — bukan lagi di framework config.
