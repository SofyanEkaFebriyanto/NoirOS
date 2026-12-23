# Analisis BloomOS 1.0 EXPERIMENTAL — OP4C7D

- **File:** `BloomOS-1.0-EXPERIMENTAL-OP4C7D-20260702.zip`
- **Ukuran:** 1.021.368.899 byte (~974 MiB), `unzip -t` lolos
- **Lokasi lokal:** `~/workspace/scratch/bloomos/`
- **Ekstrak parsial (read-only) di:** `~/workspace/scratch/noiros/bloomos-unpack/`
- **Tanggal analisis:** 27 Nov 2026

## 1. Jenis zip & struktur

- **Recovery-flashable block OTA** (gaya LineageOS), BUKAN fastboot ROM. Tidak ada `flash-all.sh` / `fastboot` image.
- Isi zip (15 file):
  - `system.new.dat.br` (668 MB terkompresi) + `system.transfer.list` + `system.patch.dat` (0 byte)
  - `vendor.new.dat.br` (342 MB terkompresi) + `vendor.transfer.list` + `vendor.patch.dat` (0 byte)
  - `boot.img` (33.554.432 byte)
  - `META-INF/com/google/android/updater-script` + `update-binary` (1,75 MB)
  - `META-INF/com/android/metadata` + `otacert`
  - `compatibility.zip` (manifest/matrix VINTF Treble)
  - `install/bin/backuptool.sh` + `backuptool.functions` (addon.d backup/restore LineageOS v16.0)
- `.patch.dat` kosong = full image baru, bukan patch incremental.

## 2. Identitas build (dari `system/build.prop`)

- **Android 9 (Pie), SDK 28**, `ro.build.version.release=9`
- **Security patch: 2022-01-05** (sudah lama, ~4,5 tahun tertinggal)
- **Build ID:** `PQ3A.190801.002`, incremental `eng.bloomo.20260702.123006`
- **Build date:** 2 Jul 2026 12:18 IST, builder `bloomoslabs` @ host `Stanlys`
- **Build type:** `eng`, **`test-keys`** (bukan release-keys)
- **Device:** `OP4C7D`, brand `OPPO`, manufacturer `oppo`, model `bloom_OP4C7D`
- **SoC:** MediaTek **MT6765 (Helio P35)**, arm64-v8a (+ 32-bit armeabi-v7a)
- **Fingerprint:** `OPPO/bloom_OP4C7D/OP4C7D:9/PQ3A.190801.002/bloomoslabs07021218:eng/test-keys`
- **Base:** LineageOS (`ro.lineage.version=BloomOS-1.0-EXPERIMENTAL-OP4C7D-20260702`, `ro.lineage.releasetype=EXPERIMENTAL`)
- **Stock base (dari `ro.build.description`):** `full_oppo6765_19581-user 9 PPR1.180610.011 eng.root.20211115.152708 release-keys` — device tree diturunkan dari firmware stock OPPO A31 (`oppo6765_19581`, build Nov 2021)
- **`ro.treble.enabled=true`, `ro.build.system_root_image=true`** (system-as-root)
- **OP4C7D = OPPO A31 (CPH2015)**: cocok dengan SoC MT6765 + referensi stock `oppo6765_19581`.

## 3. Partisi yang di-flash

| Partisi | Ukuran image | Keterangan |
|---|---|---|
| system | ~1.487 MiB (380.771 blok) | `system.new.dat.br` (brotli) |
| vendor | ~746 MiB (191.025 blok) | `vendor.new.dat.br` (brotli), **berisi vendor blob device-specific** |
| boot | 32 MiB | `boot.img` langsung |

- **Tidak ada** vbmeta, dtbo, modem/radio, firmware, atau persist — baseband/firmware tetap dari stock.
- `vendor/build.prop` tidak bisa dibaca langsung: vendor hanya ada sebagai block image terkompresi, bukan file terpisah (tidak di-decompress dalam analisis ini).

## 4. Cara flash (dari `updater-script`)

1. `assert` device harus `OP4C7D`, kalau bukan → abort `E3004`.
2. Extract `install/` ke `/tmp/install`, set permission.
3. `block_image_update` system (progress ~65%) → abort `E1001` kalau gagal.
4. `block_image_update` vendor (~10%) → abort `E2001` kalau gagal.
5. `package_extract_file("boot.img", .../by-name/boot)` — flash boot langsung.
6. Selesai, `set_progress(1.0)`.
- **Tidak ada wipe di dalam script** — wipe data/cache harus dilakukan manual di recovery (OrangeFox/TWRP) sebelum flash, sesuai instruksi umum custom ROM.
- `backuptool.sh` (addon.d) menjaga file addon (mis. GApps/Magisk) tetap hidup saat update OTA berikutnya — khas LineageOS.

## 5. Kernel / boot.img

- Format Android bootimg, page size 2048, kernel load address `0x40080000`.
- **Cmdline:** `bootopt=64S3,32N2,64N2 androidboot.hardware=mt6765 androidboot.selinux=permissive buildvariant=eng`
- **SELinux permissive** + build `eng` → build debug, bukan hardened.
- **Versi kernel tidak terbaca** dari string plaintext (kernel terkompresi di dalam boot.img); tidak ada tool unpack boot (`unpackbootimg`/`magiskboot`/`abootimg`) terinstal, dan boot.img tidak di-unpack dalam analisis ini.
- Target kernel = Android 9 / MT6765 (umumnya kernel 4.9 di perangkat ini, tapi belum terverifikasi dari file).

## 6. Treble / VINTF (`compatibility.zip`)

- Berisi `vendor_manifest.xml`, `vendor_matrix.xml`, `system_manifest.xml`, `system_matrix.xml`.
- **Audio HAL vendor: `android.hardware.audio` @ 4.0** (hwbinder).
- Ini penting buat bug volume di GSI PE 12: GSI Android 12 umumnya mengharapkan audio HAL 6.0/7.0; vendor yang hanya menyediakan 4.0 adalah kandidat kuat penyebab audio/volume tidak berfungsi (hipotesis, perlu verifikasi saat membandingkan dengan stock ROM).

## 7. GApps

- **Tidak termasuk.** Tidak ada paket Google di dalam zip, tidak ada properti `com.google` di build.prop.
- Base LineageOS memang tidak membawa GApps; GApps (OpenGApps/MindTheGapps) harus di-flash terpisah, dan `backuptool.sh` memang dirancang untuk mempertahankan GApps saat OTA.

## 8. Signing

- **Test-keys** (`ro.build.tags=test-keys`, build `eng`), sertifikat OTA standar AOSP di `otacert` (CA Android, Mountain View).
- `release-keys` hanya muncul di string `ro.build.description` warisan stock, bukan signing ROM ini.

## 9. Relevansi buat NoirOS (base PixelExperience, OPPO A31)

- **BloomOS adalah ROM device-specific, bukan GSI** — device tree OP4C7D sudah ada dan diturunkan dari stock `oppo6765_19581`. Ini sumber referensi bagus: vendor blob, konfigurasi audio, dan device tree untuk OP4C7D.
- **Jurang versi besar:** BloomOS = Android 9 (patch Jan 2022), sedangkan target NoirOS = base PixelExperience (GSI yang dicoba = Android 12). Kernel + vendor Android 9 tidak bisa langsung dipakai untuk PE 12 tanpa penyesuaian (butuh kernel/vendor yang cocok dengan PE, atau tetap pakai GSI + vendor yang diperbaiki).
- **Vendor blob tersedia** di `vendor.new.dat.br` (746 MiB) — bisa diekstrak jadi sumber blob saat build, tapi perlu dicek lisensi/asal blob-nya.
- **Bug volume GSI kemungkinan dari vendor:** audio HAL vendor 4.0 vs kebutuhan GSI 12. Stock ROM CPH2015 yang sedang dicari adalah sumber blob yang benar untuk membandingkan (versi HAL audio, `audio_param`, konfigurasi mixer).
- **Rebranding BloomOS langsung jadi NoirOS bukan jalur yang disarankan:** base-nya LineageOS Android 9 (bukan PixelExperience), patch keamanan tua, `eng` + `test-keys` + SELinux permissive. Jalur yang masuk akal: build NoirOS dari device tree PE untuk OP4C7D (kalau ada) atau dari GSI + vendor stock yang diperbaiki, dengan BloomOS sebagai referensi device tree/blob.
- **Yang masih perlu dicek:** isi `vendor/build.prop` + audio config di dalam vendor image (perlu decompress + mount), versi kernel pasti dari boot.img (perlu unpack tool), dan isi stock ROM CPH2015 sebagai pembanding.

## 10. Batasan analisis ini

- Zip hanya dibaca (read-only), tidak dimodifikasi.
- System/vendor image tidak di-decompress penuh; isi detail system (aplikasi, GApps) dan `vendor/build.prop` belum diperiksa.
- Kernel tidak di-unpack (tidak ada tool + tidak dilakukan demi keamanan).
