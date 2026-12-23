# NoirOS GSI Inspection — PixelExperience Plus 12.1 (arm64-ab-vndklite)

**Tanggal:** 27 November 2026
**Tujuan:** Langkah 1 build NoirOS jalur GSI-based — unpack + inspeksi GSI PixelExperience, lalu rencana modifikasi konkret.
**Aturan yang dipatuhi:** tidak ada yang di-flash ke HP; file `.xz` asli tidak diubah (md5 diverifikasi ulang sesudah decompress); tidak ada mount loop (tidak tersedia di sandbox); inspeksi hanya baca via `debugfs`.

---

## 1. File sumber (terverifikasi)

| Item | Nilai |
|---|---|
| File `.xz` asli | `~/workspace/scratch/bloomos/PixelExperience_Plus_arm64-ab-vndklite-12.1-20221118-UNOFFICIAL.img.xz` |
| Ukuran `.xz` | 1.429.630.628 byte |
| MD5 `.xz` (sebelum & sesudah decompress, tidak berubah) | `95394c0f9e32b22130085a4ad719b678` |
| Hasil decompress | `~/workspace/scratch/noiros/gsi-build/system.img` |
| Ukuran `system.img` | 3.742.560.256 byte (3.572 MiB / 3,49 GiB) |
| MD5 `system.img` | `bd7abd371143272632bb6404b45776a6` |
| Metode decompress | `xz -dc` streaming ke file (RAM VM saat itu hanya ~138 MB free, jadi tidak ada tool yang load image ke memori) |

## 2. Tipe image: RAW ext4, BUKAN sparse

Bukti:
- 4 byte pertama: `0x00000000` (magic sparse `0xed26ff3a` TIDAK ada).
- Magic ext4 `53 ef` ada di offset 1080 (superblock).
- `file` → `Linux rev 1.0 ext2 filesystem data, UUID=b599ab9b-1828-486e-87d2-1b76b8daeca3 (extents) (large files) (huge files)`.
- `e2fsck -n` → `clean, 7566/7616 files, 913319/913711 blocks`.

Konsekuensi: **tidak perlu unsparse.** `simg2img` memang tidak terinstall di VM ini, tapi juga tidak dibutuhkan. Untuk repack nanti, `fastboot flash system` menerima raw ext4 langsung; konversi ke sparse (via `img2simg`, juga tidak terinstall) hanya optimasi kecepatan flash, bukan syarat.

Statistik filesystem (`debugfs stats`):
- Block size 4096, 913.711 block, 7.616 inode, fitur: `ext_attr dir_index filetype extent sparse_super large_file huge_file uninit_bg dir_nlink extra_isize`.
- Volume name `/`, UUID `b599ab9b-1828-486e-87d2-1b76b8daeca3`.
- Dibuat 18 Nov 2022 08:11, terakhir di-mount di `/home/ponces/pixel/sas-creator/d` (tooling sas-creator milik ponces, maintainer GSI PE).
- **Ruang kosong: 392 block = 1.605.632 byte (~1,53 MiB), 50 inode bebas.** Ini temuan kritis — lihat §5d.

## 3. build.prop — nilai kunci

Lokasi: `/system/build.prop` (6.379 byte). Layout system-as-root: tidak ada `build.prop` di root `/`.

| Properti | Nilai |
|---|---|
| `ro.build.version.sdk` / `release` | 32 / 12 (Android 12.1) |
| `ro.build.version.security_patch` | 2022-11-05 |
| `ro.build.id` | SQ3A.220705.004 |
| `ro.build.version.incremental` | 1668758808 |
| `ro.build.fingerprint` | `google/phhgsi_arm64_ab/phhgsi_arm64_ab:12/SQ3A.220705.004/0806:userdebug/test-keys` |
| `ro.build.type` / `ro.build.tags` | `userdebug` / `test-keys` |
| `ro.build.user` / `ro.build.host` | `ponces` / `NB-PF3MFB71` |
| `ro.build.flavor` | `treble_arm64_bvN-userdebug` |
| `ro.build.date` | Fri Nov 18 08:05:07 WET 2022 |
| `ro.product.system.brand` / `device` / `manufacturer` / `model` / `name` | `google` / `generic` / `Android` / `mainline` / `mainline` |
| `ro.product.cpu.abi` / `abilist` | `arm64-v8a` / `arm64-v8a,armeabi-v7a,armeabi` |
| `ro.debuggable` | 1 |
| `ro.adb.secure` | 0 |
| `ro.secure` | 1 |
| `ro.treble.enabled` | `true` |
| `ro.control_privapp_permissions` | `enforce` |
| `org.pixelexperience.version` | `twelve_plus` |
| `org.pixelexperience.version.display` | `PixelExperience_Plus_treble_arm64_bvN-12.1-20221118-0806-UNOFFICIAL` |
| `org.pixelexperience.build_date` | `20221118-0806` |
| `org.pixelexperience.build_type` | `UNOFFICIAL` |
| `ro.system.ota.json_url` | `https://raw.githubusercontent.com/ponces/treble_build_pe/twelve/otaplus.json` |

Catatan: ini GSI **userdebug + test-keys** dengan `ro.debuggable=1` dan `ro.adb.secure=0`. Untuk ROM harian, nilai-nilai itu adalah trade-off keamanan yang sadar (debugging mudah, tapi bukan build `user` yang keras). Keputusan mengubahnya ke `user`/`release-keys` adalah keputusan terpisah — tidak dilakukan diam-diam di v1.

## 4. Layout partisi system

Struktur root (system-as-root, Treble GSI klasik):

- Symlink: `/product` → `/system/product`, `/system_ext` → `/system/system_ext`, `/system/vendor` → `/vendor`, `/bin` → `/system/bin`, `/etc` → `/system/etc`.
- `/system/product` dan `/system/system_ext` adalah direktori nyata di dalam image.
- **`/vendor` di dalam image KOSONG (hanya mountpoint).** Vendor adalah partisi terpisah saat runtime — lihat §5c.
- `/system`: `app`, `priv-app`, `bin`, `etc`, `framework`, `lib`, `lib64`, `fonts`, `usr`, `apex`, `ph`, `phh`, `build.prop`.
- `/system/phh`: file keylayout/config Treble milik phh (mis. `bv9500plus-mtk-kpd.kl`, `libnfc-nci-oreo.conf`).

### Tempat APK sistem

| Direktori | Isi (jumlah entri terhitung, termasuk `.` dan `..`) |
|---|---|
| `/system/app` | 37 entri (~35 app): Bluetooth, CameraExtensionsProxy, CaptivePortalLogin, EasterEgg, HTMLViewer, LiveWallpapersPicker, NfcNci, PacProcessor, PrintSpooler, Stk, plus overlay Treble (`treble-overlay-telephony-mtk-ims` — relevan untuk MT6765, `treble-overlay-NavBar`, `treble-overlay-SystemUI-FalseLocks`, dsb.) dan `NoCutoutOverlay.apk` langsung di dalam dir |
| `/system/priv-app` | 40 entri (~38 app): SettingsProvider, Shell, Telecom, TeleService, TelephonyProvider, DownloadProvider, FusedLocation, GooglePackageInstaller, TrebleApp, FaceUnlockService, dsb. |
| `/product/app` | 33 entri (~31 app): GApps prebuilt — CalculatorGooglePrebuilt, CalendarGooglePrebuilt, Camera2, Chrome, Chrome-Stub, Drive, GoogleContacts, GoogleTTS, LatinIMEGooglePrebuilt, Maps, Photos, PixelWallpapers2021, PrebuiltGmail, TrichromeLibrary, WebViewGoogle, dsb. |
| `/product/priv-app` | 43 entri (~41 app): PrebuiltGmsCore, Phonesky (Play Store), GoogleDialer, PrebuiltBugle, CarrierServices, GCS, DevicePersonalizationPrebuiltPixel2021, dsb. |

### File relevan lain

- **Boot animation:** `/product/media/bootanimation.zip` (3.725.631 byte). Tidak ada `/system/media` di image ini. Ada juga `/product/media/audio` (audio boot).
- **Privapp permissions:** `/system/etc/permissions/` berisi `platform.xml`, `privapp-permissions-platform.xml` (34.087 byte), `privapp-permissions-google.xml`, `privapp-permissions-me.phh.treble.app.xml` (344 byte — contoh pola penamaan untuk app Treble), `privapp-permissions-org.pixelexperience.faceunlock.xml`. Karena `ro.control_privapp_permissions=enforce`, app priv-app baru WAJIB punya file allowlist di sini.
- **Audio di system image:** `/system/etc` HANYA berisi `a2dp_audio_policy_configuration.xml`, `a2dp_audio_policy_configuration_7_0.xml`, `usb_audio_policy_configuration.xml`, dan `fake_audio_policy_volume.xml`. **Tidak ada `audio_policy_configuration.xml` dan tidak ada `audio_policy_volumes.xml` di system image** — konfigurasi audio utama dibaca dari partisi vendor saat runtime. Ini menguatkan §5c.

## 5. Rencana modifikasi NoirOS v1 (GSI-based)

### 5a. Branding

File yang diubah (semua di dalam `system.img`):

1. **`/system/build.prop`** — ganti:
   - `ro.product.system.brand=google` → `Noir`
   - `ro.product.system.name=mainline` → `NoirOS` (dan `ro.product.system.model` — lihat catatan di bawah)
   - `ro.build.display.id` dan `ro.build.description` → string NoirOS
   - `org.pixelexperience.version*` → `org.noiros.version*` (atau hapus dan ganti dengan penanda NoirOS sendiri)
   - `ro.system.ota.json_url` → endpoint OTA NoirOS nanti (untuk v1 boleh dibiarkan dulu, karena belum ada server OTA)
2. **`/product/media/bootanimation.zip`** — ganti dengan boot animation Noir (format zip `desc.txt`; resolusi layar A31 720×1600 — verifikasi `desc.txt` di dalam zip lama sebelum membuat yang baru, animasi harus cocok atau akan di-scale).
3. **Wallpaper default** — `PixelWallpapers2021` di `/product/app` adalah sumber wallpaper Pixel; ganti kontennya atau tambahkan wallpaper Noir sebagai default. (Lokasi persis wallpaper default di Settings dicek saat build.)
4. **Suara boot** — periksa isi `/product/media/audio` saat build; ganti bila perlu.

**Yang JANGAN diubah sembarangan di v1:**
- `ro.build.fingerprint` — GMS/Play Integrity bergantung pada fingerprint. Menggantinya dengan nilai karangan bisa merusak Play Store dan membuat PlayIntegrityFork harus di-setup ulang. Rekomendasi v1: **biarkan fingerprint PE apa adanya**, branding dilakukan lewat `display.id`, `brand`, dan `model` saja. (Catatan: `ro.product.system.model=mainline` yang sekarang tampil sebagai "mainline" di About phone memang jelek — mengganti `model` saja aman, fingerprint tidak ikut berubah.)
- `ro.build.type=userdebug` dan `ro.debuggable=1` — biarkan untuk v1 (memudahkan debug di HP sendiri); perubahan ke build `user` adalah keputusan keamanan terpisah.

### 5b. APK Noir Assistant sebagai system app

- **Lokasi: `/system/priv-app/NoirAssistant/NoirAssistant.apk`.**
  Alasan priv-app (bukan `/system/app`): asisten butuh overlay di atas aplikasi lain (`SYSTEM_ALERT_WINDOW`), akses notifikasi (`BIND_NOTIFICATION_LISTENER`), dan kemungkinan `WRITE_SECURE_SETTINGS` untuk ganti mode/WiFi/Bluetooth dari perintah lokal — izin-izin kelas privileged lebih tepat di priv-app.
- **Wajib tambah:** `/system/etc/permissions/privapp-permissions-<package>.xml` (ikuti pola `privapp-permissions-me.phh.treble.app.xml`) yang mengizinkan permission privileged yang dideklarasikan app. Tanpa file ini, dengan `ro.control_privapp_permissions=enforce`, permission privileged akan ditolak saat boot.
- **Signing:** permission dengan level `signature|privileged` bisa diberikan ke priv-app lewat XML allowlist; permission level `signature` murni butuh signing dengan platform key. Spek §11 menyebut izin overlay, notifikasi, dan mikrofon — ketiganya adalah runtime/user-granted, bukan signature, jadi **platform-key signing kemungkinan TIDAK dibutuhkan untuk v1**. Keputusan final menunggu manifest APK selesai ditulis (tugas terpisah).
- **Fallback:** kalau ternyata APK hanya butuh permission normal/runtime, `/system/app/NoirAssistant/` cukup. Keputusan lokasi final dibuat setelah manifest ada — priv-app adalah rencana utama.
- **Ukuran APK menentukan ruang:** lihat §5d — APK beberapa MB tidak akan muat tanpa resize atau penghapusan bloat.

### 5c. Audio fix v1.3 — TIDAK ada di system image, butuh langkah vendor terpisah

Fakta:
- File fix v1.3 (`audio_policy_configuration.xml` 23.214 byte + `audio_policy_volumes.xml` 11.328 byte, di `~/workspace/scratch/noiros/audiofix-v5/`) tinggal di **`/vendor/etc`** pada partisi vendor.
- `/vendor` di dalam `system.img` ini kosong; `/system/etc` tidak punya config audio utama (hanya include a2dp/usb). Jadi **membakar audio fix ke dalam ROM TIDAK bisa dilakukan hanya dengan mengedit system.img**.
- Vendor live di HP saat ini adalah vendor stock OPPO (mmcblk0p36) dengan overlay Magisk `noiraudiofix` v1.3 yang aktif — sudah dikonfirmasi telinga Sofyan 27 Nov ~21:00 WIB ("volume udah aman").

Rencana v1 (pragmatis):
- **Kirim NoirOS sebagai `system.img` + modul Magisk `noiraudiofix` v1.3 (sudah jadi dan terverifikasi) yang dipasang saat setup awal.** Ini mempertahankan hasil yang sudah terbukti bekerja, tanpa risiko merusak vendor.
- Membakar fix ke dalam `vendor.img` adalah langkah terpisah (pasca-v1): butuh image vendor stock yang utuh. Yang ada saat ini, `~/workspace/scratch/noiros/bloom-vendor/vendor-full.img` (1.155.788.800 byte), adalah **rekonstruksi vendor berbasis LineageOS 9 (BloomOS), BUKAN vendor stock** — jangan di-flash sebagai vendor HP tanpa verifikasi. Vendor stock sendiri baru terbaca lewat content-scan karena `transfer.list`-nya terenkripsi OPPO; ekstraksi vendor stock yang lengkap masih pekerjaan terbuka (sesuai asumsi §17 spek).

### 5d. Repack, flash, dan risiko

**Kendala ruang (kritis):**
- Hanya **~1,53 MiB bebas + 50 inode bebas** di image. APK Noir Assistant + bootanimation baru + XML tidak akan muat.
- Dua tuas: (1) **besarkan image** — `truncate` + `resize2fs` (keduanya tersedia di VM); (2) **hapus bloat** — kandidat aman untuk diperiksa: `EasterEgg`, `LiveWallpapersPicker`, overlay Treble yang tidak dipakai device ini (mis. overlay Nokia/OnePlus/Xiaomi di `/system/app`), `Chrome-Stub`/`TrichromeLibrary-Stub` bila tidak dipakai. Jangan hapus GApps di `/product` sembarangan.
- **Sebelum memutuskan seberapa besar image boleh tumbuh, ukur dulu ukuran partisi system di HP** (`adb shell blockdev --getsize64 /dev/block/by-name/system`, plus slot A/B yang aktif). Image hasil modifikasi harus tetap muat di partisi. HP ini sudah menjalankan GSI 3,49 GiB, jadi partisi ≥ 3,49 GiB — sisa headroom-nya yang belum diketahui.

**Metode edit (tanpa mount, RAM ketat):**
- Jalur utama (direkomendasikan v1): edit in-place dengan `debugfs -w` — ganti `build.prop`, ganti `bootanimation.zip`, tambah direktori + APK + XML. In-place mempertahankan semua inode dan label SELinux yang sudah ada. Setelah edit, set xattr SELinux pada file baru via `debugfs ea_set` bila perlu (HP saat ini jalan SELinux Permissive, jadi label yang hilang masih ditoleransi — tapi build yang benar sebaiknya menetapkan label).
- Jalur alternatif: ekstrak seluruh image (`debugfs rdump`), modifikasi di working dir, rebuild dengan `mke2fs -d` (mke2fs tersedia). Kelemahan: `e2fsdroid` (tool Android yang menerapkan `file_contexts`) TIDAK ada di VM — label SELinux hasil rebuild akan hilang/salah. Jalur ini ditunda kecuali jalur utama mentok.
- Tool yang tersedia: `xz`, `debugfs`, `e2fsck`, `resize2fs`, `tune2fs`, `mke2fs`/`mkfs.ext4`. Yang TIDAK ada: `simg2img`, `img2simg`, `fuse2fs`, `genext2fs`, `e2fsdroid`.

**Verifikasi sebelum flash:**
- `e2fsck -n` harus `clean`; catat MD5 image hasil modifikasi; bandingkan isi (`debugfs ls/cat`) dengan daftar perubahan yang direncanakan.

**Cara flash (belum dilakukan di langkah ini):**
- `fastboot flash system system.img` — raw ext4 diterima langsung; konversi sparse opsional saja.
- Atau OrangeFox → Install → Install Image → pilih `system.img` → partisi System. Konfirmasi dulu slot A/B yang aktif di device.
- **Risiko:** flash ke partisi yang salah atau image yang melebihi ukuran partisi = bootloop; selalu simpan cadangan GSI PE asli + backup data; boot pertama setelah flash menjalankan dexopt (lambat, ~10 menit). Magisk tinggal di `boot.img` sehingga selamat dari flash system saja; modul-modul di `/data/adb` (noiraudiofix, noirzram, Zygisk Next) juga selamat — tapi tetap diverifikasi ulang setelah flash. Ganti ROM biasanya butuh factory reset; GSI-ke-GSI se-base mungkin tidak, tapi siapkan backup dan kemungkinan wipe.
- **Tidak ada flashing di langkah ini.** Flash adalah langkah terpisah dengan persetujuan eksplisit Sofyan.

## 6. Kesesuaian dengan spek v1 (§16–§17)

- §16 langkah 1 (buktikan audio): **SELESAI** — fix v1.3 terverifikasi angka dan telinga Sofyan 27 Nov 21:00 WIB. Voice tidak lagi diblokir.
- §16 langkah 3 (jalur + mesin build): **diputuskan** — GSI-based (pilihan Sofyan 27 Nov 21:04 WIB). Mesin yang ada cukup untuk editing image (tidak perlu build AOSP penuh).
- §16 langkah 2 (token auth noir-brain): masih terbuka, sisi server, bukan bagian langkah GSI ini.
- §17 asumsi terbuka: skema token rinci (terbuka); versi kernel + isi lengkap vendor stock (terbuka sebagian — vendor stock baru content-scan); v1 teks saja vs suara: **TERJAWAB — suara bisa ikut v1** karena audio sudah beres.

## 7. Langkah berikutnya (berurutan)

1. Ukur partisi system di HP (ukuran + slot A/B aktif) — butuh HP tersambung via adb.
2. Bangun APK Noir Assistant (tugas terpisah) — ukurannya menentukan seberapa besar image harus tumbuh / bloat apa yang dihapus.
3. Siapkan aset branding (bootanimation Noir 720×1600, wallpaper, daftar edit `build.prop`).
4. Terapkan modifikasi (resize + `debugfs -w`), verifikasi `e2fsck -n` + MD5 baru.
5. Flash dengan persetujuan Sofyan, lalu jalankan skenario §14 spek di device nyata.
6. Pasca-v1: baking audio fix ke `vendor.img` (butuh ekstraksi vendor stock yang lengkap).
