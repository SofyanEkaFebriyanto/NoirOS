# NoirOS v1 — Laporan Modifikasi Image GSI

**Tanggal:** 27 November 2026, ~16:37–16:41 WIB
**Dasar:** `GSI-INSPECTION.md` (langkah 1 build GSI-based)
**Aturan dipatuhi:** kerja di salinan image; `system.img` asli tidak diubah (md5 terverifikasi tetap); **tidak ada flashing ke HP** (butuh persetujuan Sofyan terpisah).

---

## 1. File hasil

| Item | Nilai |
|---|---|
| Image hasil | `~/workspace/scratch/noiros/gsi-build/noiros-system.img` |
| Ukuran | **5.435.817.984 byte** (5,06 GiB — sama persis dengan partisi system HP, mmcblk0p37) |
| MD5 | `67308667c91e16f043af09e45abf0d0e` |
| Image asli (tidak diubah) | `system.img`, 3.742.560.256 byte, md5 `bd7abd371143272632bb6404b45776a6` (diverifikasi ulang setelah semua kerja) |
| APK sumber | `app-debug.apk`, 2.658.436 byte, md5 `a1d174d9cd005cc0fcf3caa9db38ac5b` |

## 2. Resize filesystem

- `resize2fs noiros-system.img 1327104` (1.327.104 block × 4096 byte = 5.435.817.984 byte).
- Hasil: `e2fsck -n` **clean**, 7569/11152 file, 913479/1327104 block.
- Ruang kosong sesudah modifikasi: **413.625 block ≈ 1,69 GB**, 3583 inode bebas (sebelumnya hanya ~1,53 MiB + 50 inode).

## 3. Branding — `/system/build.prop` (6.379 → 6.254 byte)

Diedit via `debugfs -w` (rm + write + `ea_set` label `u:object_r:system_file:s0`, mode diperbaiki ke 0644). 14 key diubah:

| Key | Lama | Baru |
|---|---|---|
| `ro.product.system.brand` | google | Noir |
| `ro.product.system.device` | generic | OP4C7D |
| `ro.product.system.manufacturer` | Android | Noir |
| `ro.product.system.model` | mainline | NoirOS A31 |
| `ro.product.system.name` | mainline | NoirOS |
| `ro.build.display.id` | SQ3A.220705.004 | NoirOS-12.1-20261127 |
| `ro.build.description` | treble_arm64_bvN-userdebug 12 SQ3A.220705.004 1668758808 test-keys | NoirOS-userdebug 12 SQ3A.220705.004 1668758808 test-keys |
| `org.pixelexperience.device` | treble_arm64_bvN | `org.noiros.device` = OP4C7D |
| `org.pixelexperience.version` | twelve_plus | `org.noiros.version` = one |
| `org.pixelexperience.version.display` | PixelExperience_Plus_treble_arm64_bvN-12.1-20221118-0806-UNOFFICIAL | `org.noiros.version.display` = NoirOS-12.1-20261127-UNOFFICIAL |
| `org.pixelexperience.build_date` | 20221118-0806 | `org.noiros.build_date` = 20261127 |
| `org.pixelexperience.build_date_utc` | 1668758760 | `org.noiros.build_date_utc` = 1795797545 |
| `org.pixelexperience.build_type` | UNOFFICIAL | `org.noiros.build_type` = UNOFFICIAL |
| `net.bt.name` | Android | NoirOS |

**Sengaja TIDAK diubah:** `ro.build.fingerprint` (kedua kemunculan, `google/phhgsi_arm64_ab/...:userdebug/test-keys` — GMS/Play Integrity bergantung padanya), `ro.build.type=userdebug`, `ro.debuggable=1`, `ro.build.tags=test-keys`, `ro.build.user/host`, `ro.build.flavor`, `ro.system.ota.json_url` (belum ada server OTA NoirOS; dibiarkan dulu sesuai rencana inspeksi).
**Sisa `pixelexperience` di build.prop: 0.**

## 4. APK Noir Assistant sebagai system app

- Lokasi: `/system/priv-app/NoirAssistant/NoirAssistant.apk` (2.658.436 byte, mode 0644, label `system_file`, direktori 0755).
- Byte APK di dalam image diverifikasi identik dengan APK sumber (md5 `a1d174d9cd005cc0fcf3caa9db38ac5b`, via `debugfs dump` + md5sum).
- Izin dari manifest APK (`aapt2 dump badging`): `SYSTEM_ALERT_WINDOW`, `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_SPECIAL_USE`, `PACKAGE_USAGE_STATS`, `RECEIVE_BOOT_COMPLETED`, `BIND_QUICK_SETTINGS_TILE`.
- Allowlist baru `/system/etc/permissions/privapp-permissions-id.noirstudio.assistant.debug.xml` (370 byte, mode 0644, label `system_file`), format mengikuti `privapp-permissions-me.phh.treble.app.xml`:
  - `SYSTEM_ALERT_WINDOW`, `PACKAGE_USAGE_STATS`, `BIND_QUICK_SETTINGS_TILE` (tiga izin non-normal yang dideklarasikan APK; `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_SPECIAL_USE`, `RECEIVE_BOOT_COMPLETED` adalah normal dan tidak perlu allowlist).

## 5. Boot animation baru — `/product/media/bootanimation.zip`

- **Dibuat baru** (bukan dibiarkan lama): latar hitam + teks emas `#E8B84B` "NoirOS" + garis emas + subtitle "NOIR STUDIO" (DejaVu Sans Bold, dibuat dengan PIL). Frame dicek visual — tampil bersih.
- Format: `desc.txt` = `1080 2338 30` (resolusi sama persis dengan desc.txt zip lama — layar A31 720×1600 akan di-scale oleh bootanim seperti sebelumnya), `p 1 0 part0` (fade-in 12 frame) + `p 0 0 part1` (pulse 12 frame, loop sampai boot selesai). Semua entry zip **Stored** (wajib untuk bootanimation Android).
- Ukuran: **721.451 byte** (lama 3.725.631 byte — lebih kecil 2,9 MB). Byte zip di dalam image diverifikasi identik (md5 `9f2b7ee376b2575ac9498205baef271a`).
- Mode 0644, label `system_file`.

## 6. Verifikasi akhir (semua lolos)

- `e2fsck -n` → clean.
- `system.img` asli md5 tetap `bd7abd371143272632bb6404b45776a6`.
- `debugfs cat /system/build.prop` → semua key baru ada, fingerprint utuh, 0 sisa `pixelexperience`.
- APK di image md5 = APK sumber; XML izin ada di tempatnya (mode 0644, label benar).
- Boot animation di image md5 = zip yang dibuat; desc.txt benar.

## 7. Yang TIDAK dikerjakan (sengaja)

- **Audio fix v1.3 TIDAK dibakar ke image** — file-nya tinggal di `/vendor/etc`, vendor adalah partisi terpisah dan bukan bagian `system.img`. NoirOS v1 dikirim sebagai `system.img` + modul Magisk `noiraudiofix` v1.3 (sudah terverifikasi, dikonfirmasi telinga Sofyan).
- **Wallpaper default tidak diubah** — `PixelWallpapers2021` dibiarkan; ganti wallpaper adalah pekerjaan desain lanjutan, bukan blocker v1.
- **OTA URL tidak diubah** — belum ada server OTA NoirOS.
- **Tidak ada bloat yang dihapus** — resize saja sudah memberi ruang 1,69 GB, jadi penghapusan aplikasi tidak diperlukan.

## 8. Langkah flash yang disarankan (BELUM dilakukan — butuh persetujuan Sofyan)

**Peringatan dulu:**
- Backup data HP + simpan cadangan GSI PE asli (`system.img` di folder ini, md5 di §1).
- Pastikan partisi target benar: `mmcblk0p37` (system, 5.435.817.984 byte, single-slot — `ro.boot.slot_suffix` kosong). Image hasil ukurannya sama persis dengan partisi, jadi **jangan** flash ke partisi yang lebih kecil.
- Magisk tinggal di `boot.img`, jadi flash system saja tidak menghapus Magisk/modul (`noiraudiofix`, `noirzram`, Zygisk Next) — tetap verifikasi ulang setelah boot.
- Boot pertama akan lambat (dexopt). GSI-ke-GSI se-base kemungkinan tidak butuh factory reset, tapi siapkan kemungkinan wipe.

**Perintah:**
```sh
# dari fastboot
fastboot flash system ~/workspace/scratch/noiros/gsi-build/noiros-system.img
fastboot reboot
# atau via OrangeFox: Install → Install Image → pilih noiros-system.img → partisi System
```

**Setelah flash, verifikasi di HP:**
1. About phone menampilkan Noir / NoirOS A31 / NoirOS-12.1-20261127.
2. Boot animation NoirOS tampil saat boot.
3. Noir Assistant muncul sebagai system app (bubble bisa dipanggil).
4. Volume tetap normal (modul noiraudiofix masih aktif).
5. Jalankan skenario §14 spek di device nyata.
