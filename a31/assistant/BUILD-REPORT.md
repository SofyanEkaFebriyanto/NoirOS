# Noir Assistant — BUILD REPORT (tahap 4 spek v1 NoirOS)

Tanggal: 27 Nov 2026. Status: **APK debug berhasil dikompilasi dan terverifikasi.**

## 1. Hasil

| Item | Nilai |
|---|---|
| APK | `app/build/outputs/apk/debug/app-debug.apk` |
| Ukuran | 2.658.436 byte (2,6 MB) |
| MD5 | `a1d174d9cd005cc0fcf3caa9db38ac5b` |
| Package | `id.noirstudio.assistant.debug` (suffix `.debug`) |
| versionName / versionCode | `0.4.0-stage4` / 1 |
| compileSdk / minSdk / targetSdk | 36 / 31 (Android 12) / 34 |
| Build | `./gradlew assembleDebug` → **BUILD SUCCESSFUL** (1m 15s pada build ulang) |
| Verifikasi | `aapt2 dump badging` (package, izin, MainActivity), `aapt2 dump xmltree` (activity + 2 service + receiver), `dexdump` (semua kelas ada di dex) |

**Belum diuji di HP** — SSH ke laptop putus sejak 27 Nov 19:57, jadi APK belum
di-install dan perilaku runtime (bubble, overlay, tile) belum terbukti di
device. Yang terbukti di tahap ini: kompilasi, packaging, manifest, dan isi dex.

## 2. Stack yang dipilih + alasan

**Native Kotlin (bukan Flutter).**

| Komponen | Versi | Keterangan |
|---|---|---|
| AGP | 9.1.0 | Marker ada di repo Maven lokal |
| Kotlin | 2.2.21 (stdlib + plugin) | Varian jar `-gradle813` lengkap di repo lokal |
| Gradle | 9.3.1 (ter-cache di `~/workspace/tools/gradle-home`) | Dipanggil langsung via `./gradlew` |
| JDK | Temurin 17.0.20.1 (`~/workspace/tools/jdk17`) | Syarat AGP 9.x |
| Android SDK | platform android-36, build-tools 35.0.0 | `sdk.dir` di `local.properties` |
| Dependensi aplikasi | hanya `kotlin-stdlib` | **Tanpa AndroidX** — semua API dari framework |

Alasan native:

1. **Ringan di HP 4 GB.** Service bubble harus hidup terus; Flutter menambah
   engine ±10–20 MB + RAM runtime. Semua yang dibutuhkan tahap 4
   (WindowManager overlay, TileService, foreground service, UsageStats)
   tersedia di framework Android.
2. **Toolchain native sudah lengkap di VM ini.** AGP + plugin Kotlin +
   Gradle 9.3.1 + JDK 17 semuanya ter-cache; Flutter tidak diperlukan.
3. **Kontrol sistem penuh.** Overlay `TYPE_APPLICATION_OVERLAY`, QS tile,
   dan foreground service adalah API framework — tidak ada lapisan tambahan.

## 3. Struktur proyek

```
noir-assistant-app/
├── settings.gradle.kts          # pluginManagement: repo lokal dulu, remote fallback
├── build.gradle.kts             # root (kosong)
├── gradle.properties            # preferIPv4Stack, daemon=false (quirk IPv6, §7.1)
├── local.properties             # sdk.dir
├── gradlew                      # eksekusi biner Gradle 9.3.1 ter-cache (offline-safe)
├── .gradle-home/                # GRADLE_USER_HOME lokal proyek (lihat §7.2)
│   └── gradle.properties -> symlink ke file yang sama di tools/gradle-home
├── tools/
│   ├── extract-sprite.py        # regenerasi NoirSprite.kt dari asset (lihat §7.6)
│   ├── sprite-preview.png       # pratinjau sprite 48x99 (6x)
│   └── sprite-preview-blink.png # pratinjau frame kedip
└── app/
    ├── build.gradle.kts         # AGP 9.1.0, Kotlin 2.2.21, minSdk 31
    └── src/main/
        ├── AndroidManifest.xml  # MainActivity, AssistantService, TileService, BootReceiver
        ├── res/values/          # strings.xml, colors.xml, themes.xml
        ├── res/mipmap-xxxhdpi/  # ic_launcher(.png|_round.png) dari sprite
        └── java/id/noirstudio/assistant/
            ├── MainActivity.kt        # layar penyiapan + status izin/service
            ├── AssistantService.kt    # foreground service: bubble + overlay
            ├── BubbleView.kt          # bubble 60dp: drag/tap/long-press/dismiss
            ├── ChatOverlayView.kt     # overlay chat: header, pesan, input, swipe-down
            ├── NoirAvatarView.kt      # render sprite nearest-neighbor + kedip
            ├── NoirSprite.kt          # data piksel 48x99 + palet (generated)
            ├── Prefs.kt               # posisi bubble, switch, daftar hide
            ├── FullscreenWatcher.kt   # sembunyi saat video/game (UsageStats)
            ├── AssistantTileService.kt# QS tile toggle bubble
            ├── BootReceiver.kt        # nyalakan service setelah boot
            └── stubs/                 # NoirBrainClient, LocalCommands,
                                       # QuickCapture, OutboxStore, VoicePipeline
```

## 4. Fitur yang sudah jalan (kerangka tahap 4)

- **Foreground service** (`AssistantService`, `START_STICKY`, notifikasi
  ongoing + aksi "Sembunyikan"). Boot receiver menyalakan ulang service
  kalau bubble memang aktif sebelum HP mati.
- **Bubble ~56dp** (view 60dp incl. dot status): avatar crop kepala/badan atas,
  titik kuning Offline di tepi, border emas tipis. Bisa diseret ke mana saja;
  saat dilepas, snap ke tepi kiri/kanan terdekat (animasi 150 ms). Posisi
  terakhir disimpan di SharedPreferences dan dipulihkan setelah restart.
- **Tap** buka overlay (bubble disembunyikan sementara, kembali saat overlay
  ditutup). **Long-press** membuka PopupMenu: Sembunyikan, Pindah posisi,
  Pengaturan (buka MainActivity), Matikan bubble.
- **Area buang**: saat bubble diseret, muncul target di bawah-tengah layar;
  dilepas di sana = bubble tersembunyi (toast: panggil lagi dari QS tile).
- **Idle fade (§12)**: setelah 10 detik tanpa interaksi, bubble meredup ke
  alpha 0,55 dan kedip avatar dimatikan; sentuhan mengembalikan alpha 1,0
  dan kedip.
- **Overlay chat**: panel bawah 68% layar di atas aplikasi lain
  (`TYPE_APPLICATION_OVERLAY`), header berisi avatar badan penuh + chip
  "● Offline" kuning, riwayat pesan sesi berjalan, input teks + tombol Kirim,
  geser header ke bawah >120dp menutup overlay, tombol ✕ dan tombol back
  juga menutup. Keyboard: window dibuat non-focusable agar tidak merebut
  fokus aplikasi di bawah; saat EditText disentuh, flag focusable dibuka
  sementara agar keyboard muncul.
- **Avatar**: sprite 48x99, palet 28 warna, data sebagai kode (tanpa file
  gambar saat runtime). Render nearest-neighbor (`isFilterBitmap = false`,
  fit-center agar aspek tidak ketarik). Bubble pakai crop baris 0–56
  (kepala + badan atas), overlay pakai badan penuh. Kedip idle: mata
  tertutup 150 ms setiap ~3,2–4,0 detik, hanya saat view menempel dan
  bubble tidak redup.
- **Quick Settings tile**: ketuk = hidupkan service/tampilkan bubble atau
  sembunyikan bubble; kalau izin overlay belum ada, buka MainActivity.
  Status tile aktif/nonaktif mengikuti visibilitas bubble.
- **Sembunyi saat fullscreen (versi sederhana)**: `FullscreenWatcher` cek
  aplikasi foreground tiap 3 detik lewat UsageStatsManager (hanya saat bubble
  tampil dan layar menyala); daftar bawaan YouTube, Netflix, Disney+,
  TikTok, VLC, MX Player, Prime Video, dsb. Kalau izin akses penggunaan
  belum diberikan, watcher diam saja (fitur mati dengan anggun).
- **Layar penyiapan** (`MainActivity`): status izin overlay, akses
  penggunaan, service, bubble; tombol minta izin, mulai/matikan bubble,
  buka overlay untuk tes.

## 5. Yang masih stub (BUKAN implementasi pura-pura)

Semua di `stubs/`, masing-masing berlabel `STUB — tahap X` + komentar TODO:

| Stub | Tahap | Perilaku tahap 4 |
|---|---|---|
| `NoirBrainClient` | 5 | `offlineReply()` mengembalikan pesan jujur bahwa server belum tersambung. Tidak ada HTTP, token, atau jawaban palsu. |
| `LocalCommands` | 6 | `match()` selalu false. Timer/WiFi/Bluetooth/buka app/mode belum ada. |
| `QuickCapture` | 7 | `guessDestination()` selalu null. Tiga chip + routing belum ada. |
| `OutboxStore` | 7 | `pendingCount()` = 0, `enqueue()` = false (sengaja tidak menyimpan apa pun). |
| `VoicePipeline` | 8 | `isEnabled()` = false. SpeechRecognizer + Gemini TTS belum ada. |

Pesan yang diketik di overlay tampil di riwayat sesi saja, lalu dibalas
teks stub di atas. Status selalu **Offline** (titik kuning di bubble,
chip kuning di overlay) — tidak ada pemeriksaan koneksi sama sekali (§12:
tanpa polling jaringan).

## 6. Anggaran performa §12 — cara dipatuhi

- Tidak ada animasi terus-menerus saat idle: kedip hanya pergantian bitmap
  tiap ~3–4 detik (150 ms), dimatikan saat bubble meredup; tidak ada
  Choreographer/animator berjalan.
- Tidak ada polling jaringan: tidak ada HTTP, tidak ada cek koneksi.
- Polling lokal satu-satunya: `FullscreenWatcher` tiap 3 detik, hanya saat
  bubble tampil dan layar menyala (berhenti saat screen off / bubble hilang).
- Tidak ada model di HP; overlay hanya memuat riwayat sesi berjalan.
- APK 2,6 MB; dependensi runtime hanya Kotlin stdlib.

## 7. Kendala toolchain + cara mengatasinya

### 7.1 Gradle daemon hang di loopback IPv6-mapped (quirk AGENTS.md)
`org.gradle.jvmargs` sudah berisi `-Djava.net.preferIPv4Stack=true` dan
`org.gradle.daemon=false` (di `gradle-home/gradle.properties` maupun
`gradle.properties` proyek). `gradlew` juga mengekspor
`JAVA_TOOL_OPTIONS=-Djava.net.preferIPv4Stack=true` untuk semua JVM.

### 7.2 Init script Gradle menghapus semua repo remote
`GRADLE_USER_HOME/init.d/local-repo.init.gradle` (milik setup Flutter)
menghapus semua repository dari `pluginManagement` dan
`dependencyResolutionManagement` (hook `settingsEvaluated`) dan hanya
menyisakan repo Maven lokal. Akibatnya artefak yang tidak ada di repo lokal
(aapt2, plugin marker) tidak pernah dicari ke remote — build gagal dengan
"Could not find ..." yang hanya mencantumkan repo lokal.
**Solusi:** proyek memakai `GRADLE_USER_HOME` lokal (`.gradle-home/`)
tanpa init script itu. `.gradle-home/gradle.properties` adalah **symlink**
ke file yang sama di `tools/gradle-home` (proxy egress + daemon=false),
jadi tidak ada salinan kredensial. Repo lokal tetap prioritas pertama di
`settings.gradle.kts` dan `buildscript` (offline-first dipertahankan).
Percobaan alternatif yang GAGAL: init script `-I` yang menambahkan kembali
repo remote di `settingsEvaluated` (kalah urutan dengan hook local-repo)
dan di `gradle.projectsLoaded` (Gradle melarang mutasi repo settings di
luar evaluasi settings).

### 7.3 Buildscript classpath hanya memakai repo lokal
Tanpa blok `buildscript { repositories { ... } }` di `app/build.gradle.kts`,
classpath plugin AGP hanya di-resolve dari repo lokal dan dependensi
transitifnya gagal. **Solusi:** blok `buildscript` eksplisit (lokal dulu,
`google()` + `mavenCentral()` sebagai fallback).

### 7.4 TLS MITM egress proxy: JVM tidak percaya sertifikat proxy
Setelah repo remote aktif, Gradle gagal `PKIX path validation failed`
saat GET dari Google Maven / Maven Central. **Solusi:** bundle CA sistem
diimpor ke truststore JDK 17 (`cacerts`) — 121 sertifikat, semua berhasil.
Setelah itu Gradle bisa mengunduh artefak yang hilang dari remote.

### 7.5 Kotlin 2.4.0 kekurangan varian jar `-gradle813`
Repo lokal punya `kotlin-gradle-plugin` 2.4.0 polos, tapi tidak punya varian
`-gradle813` yang dibutuhkan Gradle 9.3; metadata `.module` lokal membuat
Gradle tidak fallback ke remote untuk file jar-nya. **Solusi:** pakai
Kotlin **2.2.21** yang varian `-gradle813`-nya lengkap di repo lokal
(untuk `kotlin-gradle-plugin`, `-api`, dan `fus-statistics-gradle-plugin`).

### 7.6 AGP 9.1.0 tidak butuh plugin Kotlin terpisah
Sejak AGP 9.0 dukungan Kotlin sudah built-in; `apply(plugin =
"org.jetbrains.kotlin.android")` ditolak dengan pesan "no longer required".
**Solusi:** plugin Kotlin tidak diterapkan; hanya `kotlin-stdlib` sebagai
dependensi library. (Sebelumnya plugin Kotlin sempat dicoba lewat
`plugins {}` dan lewat `buildscript` + `apply()` — keduanya tidak jalan
di AGP 9.1.0.)

### 7.7 AGP 9.1.0 membundel Kotlin 2.2.10 (tanpa varian `-gradle813`)
Setelah plugin Kotlin dihapus, AGP menarik Kotlin 2.2.10 bawaannya yang
varian `-gradle813`-nya juga tidak ada di repo lokal. **Solusi:**
`resolutionStrategy.force(...)` di `buildscript` ke 2.2.21 untuk
`kotlin-gradle-plugin`, `-api`, `fus-statistics-gradle-plugin`, dan
`kotlin-stdlib` (patch line yang sama, kompatibel).

### 7.8 Kotlin DSL menolak API deprecated sebagai error
`buildFeatures.renderScript` dan `kotlinOptions.jvmTarget` ditolak saat
kompilasi script. **Solusi:** hapus `renderScript`, migrasi ke
`compilerOptions { jvmTarget.set(JvmTarget.JVM_17) }`.

### 7.9 Literal palet sprite bertipe Long, bukan Int
Generator sprite menulis `0xFF000000` (≥ 2^31) yang di Kotlin terinferensi
sebagai `Long`, sementara `intArrayOf` butuh `Int`. **Solusi:**
`tools/extract-sprite.py` menulis `0xFF000000.toInt()` untuk tiap entri
palet, lalu regenerasi `NoirSprite.kt`.

### 7.10 `noirSprites.js` asli tidak ditemukan di workspace
File `~/workspace/noir-studio/src/noirSprites.js` sudah tidak ada (repo
noir-studio hilang dari workspace, kemungkinan VM replace). **Solusi:**
sprite diregenerasi dari asset sumber yang sama,
`~/workspace/avatars/saved/noir-pixelart.webp` (1600x1600): bbox ketat
719x1487 (rasio 0,484 ≈ target 48/99 = 0,485, nyaris pas), resize
nearest-neighbor ke 48x99, kuantisasi ke 27 warna + 1 slot khusus biru
mata (`#ACC0DB`, 13 piksel — median-cut biasa menenggelamkan mata karena
luasnya kecil), putih jadi transparan. Hasil: 26 warna opaque + biru mata
+ transparan = 28 entri palet. Frame kedip dibuat dengan mengganti piksel
mata ke hitam wajah. Pratinjau: `tools/sprite-preview.png` (dan
`-blink.png`). Detail highlight sepatu sedikit lebih gelap dari aslinya —
diterima untuk kerangka.

## 8. Cara build ulang

```sh
cd ~/workspace/scratch/noiros/noir-assistant-app
./gradlew assembleDebug
# APK: app/build/outputs/apk/debug/app-debug.apk
```

Prasyarat: `~/workspace/tools/` utuh (jdk17, android-sdk, gradle-home).
Build pertama dengan `GRADLE_USER_HOME` baru mengunduh artefak yang hilang
dari remote (±3,5 menit); build ulang ±1 menit. Jangan pakai
`GRADLE_USER_HOME=~/workspace/tools/gradle-home` langsung (lihat §7.2).

## 9. Yang belum diuji / langkah berikutnya

1. **Install di OPPO A31 saat SSH laptop pulih** (`adb install
   app-debug.apk`), lalu uji skenario 1–2 §14: tap bubble di atas 3 aplikasi
   berbeda (overlay terbuka, posisi aplikasi tidak hilang, swipe-down
   menutup), seret/sembunyikan/panggil lagi bubble (snap tepi, posisi
   diingat setelah restart, tile memanggil lagi).
2. Uji long-press menu, area buang, idle fade 10 detik, sembunyi otomatis
   saat YouTube/TikTok (butuh izin akses penggunaan).
3. Uji keyboard di overlay (toggle `FLAG_NOT_FOCUSABLE`) — bagian paling
   rawan, belum terbukti di device.
4. Tahap 5: `NoirBrainClient` (chat ke noir-brain + token auth + indikator
   Online) — butuh token scheme diputuskan dan endpoint P0 diperbaiki
   (di luar tahap 4).
