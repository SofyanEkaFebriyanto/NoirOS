# Investigasi Audio NoirOS — OPPO A31 (OP4C7D / CPH2015)

Tanggal: 27 Nov 2026
Tujuan: buktikan akar bug volume di GSI PixelExperience 12.1 dan tentukan jalur perbaikan konkret.
File asli TIDAK diubah. Tidak ada upload ke Drive.

## Ringkasan eksekutif

**Hipotesis awal ("vendor cuma sediakan audio HAL 4.0, GSI 12 butuh 6.0/7.0") TERBUKTI SALAH sebagai penyebab hard-fail.**
Bukti dari file:

- Vendor stock DAN vendor BloomOS sama-sama mendeklarasikan
  `android.hardware.audio` **4.0** + `android.hardware.audio.effect` **4.0**,
  dengan `target-level="3"` (Android 9).
- Matriks framework di dalam GSI PE 12.1 menerima audio **4.0 pada level 3**,
  5.0 pada level 4, 6.0 pada level 5, dan 6.0/7.0 pada level 6.
  libvintf memakai level dari vendor manifest (3), jadi cek kompatibilitas
  **LOLOS** untuk vendor ini.
- Sisi system GSI membawa client library HIDL audio 4.0–7.0 dan init
  audioserver yang me-restart `vendor.audio-hal-4-0-msd` — framework memang
  dirancang untuk bicara ke HAL 4.0.
- Stack audio vendor lengkap dan self-consistent: service binary + rc,
  impl HIDL 4.0, `audio.primary.mt6765.so` (2,2 MB), semua library MTK
  yang dibutuhkan ada di vendor.

**Jadi bug volume BUKAN penolakan versi HAL.** Penyebab paling mungkin ada di
runtime, bukan di deklarasi versi — lihat §7. Bukti paling kuat yang masih
kurang adalah log dari device nyata (`logcat`, `lshal`); itu langkah termurah
berikutnya (§9).

---

## 1. Metode & alat

- `unzip` untuk mengeluarkan file dari ozip/zip (hanya file yang dibutuhkan).
- Brotli decompress via modul Python `brotli` 1.1.0 (tidak ada binary `brotli`).
- `sdat2img.py` (ditulis sendiri, `~/workspace/scratch/noiros/sdat2img.py`):
  konversi `.dat` + `transfer.list` standar menjadi raw image.
  **Bug yang ditemukan & diperbaiki selama kerja:** format range AOSP adalah
  `"<n>,b1,b2,..."` di mana `n` = jumlah *bound* yang mengikuti (2 per range),
  bukan jumlah range. Versi pertama script salah dan gagal dengan
  `AssertionError: range count mismatch: 8,0,76,78,80,88,218,4498,5314`.
- `dumpe2fs` / `debugfs` (e2fsprogs 1.47.0) untuk membaca image ext4.
- **Mount loop GAGAL** di sandbox ini (dicoba 2x):
  `mount -o loop,ro vendor.img mnt` → `mount: ... mount failed: No such file or directory`,
  exit 32. Penyebab: `/dev/loop*` tidak ada di container ini, dan `dmesg`
  ditolak (`read kernel buffer failed: Operation not permitted`).
  Semua ekstraksi akhirnya memakai `debugfs` (berhasil).
- GSI tidak di-unpack penuh (3,5 GB). Isinya dibaca dengan cara streaming:
  `xz -dc <gsi.xz> | strings | grep ...` dan `xz -dc | grep -a ...`.
  Satu kali proses streaming sempat mati karena service restart; diulang dan selesai.
- `readelf`, `strings`, `file` untuk analisis binary.

Direktori kerja: `~/workspace/scratch/noiros/stock-vendor/`,
`~/workspace/scratch/noiros/bloom-vendor/`, `~/workspace/scratch/noiros/gsi-probe/`.

## 2. Temuan: transfer.list stock terenkripsi (penghalang utama)

`vendor.transfer.list` di dalam ozip stock **bukan** transfer list standar.
Isi lengkap (8192 byte):

```
OPPOENCRYPT!\x00\x00\x00\x00  4015\x00...
64b9217b68f823afb1edb6fa33760becded91a0c
google_patch=20200605
ota-id=CPH2015PUEX_11.A.37_0370_202006101501
ota-property-files=metadata:69:292
ota-required-cache=0
ota-type=BLOCK
ota_version=CPH2015PUEX_11.A.37_0370_202006101501
patch_type=1
post-timestamp=1591774286
pre-device=OP4C7D
version_name=CPH2015EX_11_A.37
wipe=0
```

- Payload terenkripsi mulai offset **4176**, panjang **4016 byte**
  (angka header `4015` ≈ panjang plaintext). `system.transfer.list`
  (28128 byte) punya struktur sama: payload mulai offset 4176,
  panjang 23952 byte, angka header `23950`.
- Payload terdistribusi merata ke 256 nilai byte (uji XOR gagal total:
  skor single-byte XOR terbaik 0,062 = acak; repeating-key `OPPOENCRYPT!`
  dan SHA1 header juga gagal). Ini cipher beneran (gaya AES), bukan XOR.
- `update-binary` stock (1,8 MB) mengandung string `OPPOENCRYPT!` dan
  `transfer_list argument to %s must be blob` — kunci dekripsinya ada di
  binary itu, tidak bisa diambil dari `strings` saja.
- **Akibat:** `sdat2img` TIDAK bisa dipakai langsung untuk vendor stock.
  Updater-script stock tetap memanggil
  `block_image_update("/dev/block/platform/bootdevice/by-name/vendor",
  package_extract_file("vendor.transfer.list"), "vendor.new.dat.br",
  "vendor.patch.dat")` — OPPO mendekripsi transfer list itu di dalam
  recovery/device, bukan di sini.

**Solusi yang dipakai untuk stock:** baca langsung dari stream `.dat`
yang sudah di-brotli-decompress (764.833.792 byte = 186.727 blok),
dengan dua cara:

1. **Reader ext4 group-0** (`stock_group0.py`): parse superblock + GDT
   dari head stream, lalu petakan blok group 0 lewat block bitmap.
   Terbukti head stream kontigu (superblock + GDT + bitmap@70 +
   inode table@72 semuanya cocok dengan geometri Bloom yang sudah
   terverifikasi via `dumpe2fs`). TAPI peta ini salah untuk blok data:
   penyebabnya adalah perintah `zero` di transfer list — blok yang
   teralokasi tapi isinya nol TIDAK masuk ke stream `.dat` (di Bloom ada
   4 perintah `zero` total 3.355 blok, termasuk 1.024 blok di group 0:
   `(76,78),(80,88),(218,730),(3986,4488)`), sehingga offset stream
   bergeser terhadap nomor blok partisi. Gejala yang terlihat:
   inode root (inode 2) terparse sempurna (`mode 040755, size 4096,
   1 extent start=562`) tapi isi pada offset stream 562 adalah kode ARM
   (`FATAL Stack Smashing detected...`), bukan direktori.
   Pelajaran: tanpa transfer list asli, peta blok tidak bisa
   direkonstruksi hanya dari bitmap.
2. **Content-scan** (yang berhasil): cari file berdasarkan isi di dalam
   stream `.dat`. File ext4 mulai tepat di batas blok 4096, jadi
   `offset % 4096 == 0` + konten yang dikenali = awal file yang valid.
   Dengan cara ini berhasil dibaca dari stock: `manifest.xml` lengkap,
   `build.prop`, dan `audio_policy_configuration.xml` lengkap (lihat §3).

Angka geometri stock (dari superblock di `.dat`, terverifikasi `dumpe2fs`):
block count **282175** (1.155.788.800 byte), block size 4096,
inodes 70560, free blocks 95361 → teralokasi 186.814 blok;
stream `.dat` berisi 186.727 blok (selisih 87 blok = blok nol yang
tidak ditulis stream). Group 0–4: 0 free blocks (penuh); group 5:
11340 free; group 6: 32276 free; group 7: 32206 free; group 8: 19539 free.

## 3. Temuan: vendor STOCK (A.37, 10 Jun 2020) — dibaca langsung dari `.dat`

File bukti tersimpan di `stock-vendor/extracted/`
(`manifest.xml` 25.231 byte, `build.prop` 6.857 byte,
`audio_policy_configuration.xml` 14.793 byte).

### 3.1 `vendor/build.prop` (awal file di stream offset 24174592)

```
ro.product.first_api_level=28
ro.vendor.build.date=Wed Jun 10 15:24:35 CST 2020
ro.vendor.build.date.utc=1591773875
ro.vendor.build.security_patch=2020-06-05
ro.product.board=oppo6765_19581
ro.board.platform=mt6765
ro.vendor.oppo.build.id=PPR1.180610.011
ro.vendor.mediatek.version.release=alps-mp-p0.mp3.tc16sp-V1.265
ro.mediatek.platform=MT6765
```

Catatan: baris `ro.vendor.build.fingerprint` **tidak ada** di build.prop
vendor stock ini (dicari di seluruh 8192 byte awal file — nihil).
Patcher v1.2 membawa build.prop lain yang punya fingerprint
`OPPO/CPH2015/OP4C7D:9/PPR1.180610.011/1572000930:user/release-keys`
(lihat §6) — jadi build.prop patcher BUKAN salinan persis build.prop A.37.

### 3.2 `vendor/etc/vintf/manifest.xml` (awal file di stream offset 192143360)

```xml
<manifest version="1.0" type="device" target-level="3">
    <hal format="hidl">
        <name>android.hardware.audio</name>
        <transport>hwbinder</transport>
        <version>4.0</version>
        <interface>
            <name>IDevicesFactory</name>
            <instance>default</instance>
        </interface>
        <fqname>@4.0::IDevicesFactory/default</fqname>
    </hal>
    <hal format="hidl">
        <name>android.hardware.audio.effect</name>
        <transport>hwbinder</transport>
        <version>4.0</version>
        <interface>
            <name>IEffectsFactory</name>
            <instance>default</instance>
        </interface>
        <fqname>@4.0::IEffectsFactory/default</fqname>
    </hal>
```

**Audio HAL stock = 4.0 / effect 4.0, target-level 3.** Tidak ada entri
`android.hardware.soundtrigger` di manifest (file `.so`
`sound_trigger.primary.mt6765.so` tetap ada di `/lib/hw`, tapi tidak
diekspor sebagai HAL HIDL).

### 3.3 `vendor/etc/audio_policy_configuration.xml` (awal file di stream offset 89169920)

- `<audioPolicyConfiguration version="1.0">`, modul primary
  `halVersion="3.0"`.
- `<globalConfiguration speaker_drc_enabled="false"/>`
- attachedDevices: `Speaker, Earpiece, Built-In Mic, Built-In Back Mic,
  FM Tuner In, Voice Call In`
- `primary output`: flags `AUDIO_OUTPUT_FLAG_PRIMARY|AUDIO_OUTPUT_FLAG_FAST`,
  profil `AUDIO_FORMAT_PCM_32_BIT` + `PCM_16_BIT`, 44100/48000 Hz, stereo.
- `deep_buffer`: PCM_32_BIT + PCM_16_BIT, 44100/48000 Hz.
- **TIDAK ADA mixPort `compressed_offload`.**
- `primary input`: `maxActiveCount="0"`.
- **DevicePort `Speaker` TIDAK punya elemen `<gains>`** — hanya 2 profil
  (PCM_32_BIT + PCM_16_BIT, 44100/48000, stereo).
- Route Speaker ← `primary output, deep_buffer, FM Tuner In`.
- Include: `a2dp_audio_policy_configuration.xml`,
  `usb_audio_policy_configuration.xml`,
  `r_submix_audio_policy_configuration.xml`,
  `audio_policy_volumes.xml`, `default_volume_tables.xml`
  (TIDAK ada include `hearing_aid_audio_policy_configuration.xml`).
- File pendukung terkonfirmasi ada di stream stock (content-scan):
  marker `DEFAULT_DEVICE_CATEGORY_SPEAKER_VOLUME_CURVE`
  (audio_policy_volumes.xml) dan `Common_SPK_INT`
  (audio_param/Volume_AudioParam.xml) ditemukan.
- String `mixer_paths` muncul 4x di stream, semuanya di dalam binary
  (kemungkinan pesan error/fallback di `audio.primary.mt6765.so`),
  BUKAN sebagai file `mixer_paths*.xml` — konsisten dengan Bloom
  (tidak ada file mixer_paths di vendor; MTK tidak memakainya).

## 4. Temuan: vendor BLOOMOS (direkonstruksi penuh, terverifikasi)

`bloom-vendor/vendor.img` (191025 blok = 782.438.400 byte) hasil
`sdat2img.py` dari `vendor.transfer.list` standar
(`4 / 191025 / 0 / 0`, 184 perintah `new`, 4 perintah `zero`,
total blok `new` = 187.670).
`dumpe2fs -h`: volume `vendor`, UUID `928bcee1-0e99-5b60-97a9-a42d838050ff`,
block count 282175, inode 70560, free blocks 94419.
`debugfs` membaca `/` dengan benar (lost+found, bin, etc, lib, lib64,
build.prop, ...). Image yang di-pad nol sampai 282175 blok
(`bloom-vendor/vendor-full.img`, 1.155.788.800 byte) lolos
`e2fsck -n`: `vendor: clean, 2067/70560 files, 187756/282175 blocks`
→ **siap di-flash untuk pengujian** (lihat §8, jalur 3).

### 4.1 `vendor/build.prop`

```
ro.product.first_api_level=28
ro.vendor.build.date=Thu Jul 2 12:18:47 IST 2026
ro.vendor.build.security_patch=2021-08-01
ro.vendor.build.fingerprint=OPPO/bloom_OP4C7D/OP4C7D:9/PQ3A.190801.002/bloomoslabs07021218:eng/test-keys
ro.product.board=oppo6765_19581
ro.board.platform=mt6765
ro.vendor.oppo.build.id=PPR1.180610.011
ro.vendor.mediatek.version.branch=alps-mp-p0.mp3.tc16sp
ro.vendor.mediatek.version.release=alps-mp-p0.mp3.tc16sp-V1.265
ro.mediatek.platform=MT6765
```

Cabang MTK **sama persis** dengan stock (`alps-mp-p0.mp3.tc16sp-V1.265`).
Fingerprint dan tanggal build jelas milik BloomOS, tapi basis vendor-nya
stock `oppo6765_19581`.

### 4.2 `vendor/etc/vintf/manifest.xml` (25.955 byte)

```xml
<manifest version="1.0" type="device" target-level="3">
    <hal format="hidl">
        <name>android.hardware.audio</name>
        <transport>hwbinder</transport>
        <version>4.0</version>
        <interface>
            <name>IDevicesFactory</name>
            <instance>default</instance>
        </interface>
        <fqname>@4.0::IDevicesFactory/default</fqname>
    </hal>
    <hal format="hidl">
        <name>android.hardware.audio.effect</name>
        <transport>hwbinder</transport>
        <version>4.0</version>
        <interface>
            <name>IEffectsFactory</name>
            <instance>default</instance>
        </interface>
        <fqname>@4.0::IEffectsFactory/default</fqname>
    </hal>
```

**Sama dengan stock: audio 4.0 / effect 4.0, target-level 3.**
File `bloomos-unpack/compat/vendor_manifest.xml` (dari `compatibility.zip`)
yang dikutip analisis sebelumnya isinya cocok dengan ini — verifikasi
ulang dari image asli selesai.

### 4.3 Audio HAL: binary & service (lengkap)

`/bin/hw/android.hardware.audio@4.0-service-mediatek` (10.840 byte,
ELF 32-bit ARM). `/etc/init/android.hardware.audio@4.0-service-mediatek.rc`
(907 byte):

```
service vendor.audio-hal-4-0 /vendor/bin/hw/android.hardware.audio@4.0-service-mediatek
    class hal
    user audioserver
    group audio camera drmrpc inet media mediadrm net_bt net_bt_admin net_bw_acct system sdcard_rw
    ioprio rt 4
    oneshot
    interface android.hardware.audio@4.0::IDevicesFactory default
```

NEEDED service binary (32-bit): `libbinder, libhidlbase, libhidltransport,
liblog, libutils, libcutils, libhardware, android.hardware.audio@4.0,
android.hardware.audio.common@4.0, android.hardware.audio.effect@4.0,
android.hardware.bluetooth.a2dp@1.0, android.hardware.soundtrigger@2.1,
android.hardware.broadcastradio@1.0, android.hardware.broadcastradio@1.1,
vendor.mediatek.hardware.audio@4.1, libc++, libc, libm, libdl`.

`/lib/hw` (32-bit) dan `/lib64/hw` (64-bit) — isi audio:

| File | 32-bit | 64-bit |
|---|---|---|
| `audio.primary.mt6765.so` | 2.244.804 | 2.239.832 |
| `android.hardware.audio@4.0-impl-mediatek.so` | 209.520 | 266.368 |
| `android.hardware.audio.effect@4.0-impl.so` | 209.520 | 333.672 |
| `audio.usb.mt6765.so` | 41.676 | 69.576 |
| `audio.r_submix.mt6765.so` | 46.096 | 69.744 |
| `sound_trigger.primary.mt6765.so` | 41.008 | 68.936 |
| `audio.primary.default.so` (stub) | 11.596 | 68.864 |
| `audio.usb.default.so` | 19.764 | 68.936 |
| `audio.r_submix.default.so` | 33.148 | 69.696 |

`vendor.mediatek.hardware.audio@4.1.so` ada di `/lib` (195.252) dan
`/lib64` (270.800). Library MTK lain yang dibutuhkan
`audio.primary.mt6765.so` (64-bit, `readelf -d`) semuanya ada di vendor
`/lib64`: `libaudiotoolkit_vendor.so`, `libladder.so`,
`libaudio_engineer_test.so`, `libccci_util.so`, `libaedv.so`,
`libtinycompress.so`, `libtinyxml.so`, `libalsautils.so`.
(Tidak ada di vendor `/lib64`: `libtinyalsa.so`, `libaudioutils.so`,
`libmedia_helper.so`, `libhardware.so`, `libhardware_legacy.so` —
itu library VNDK, dipasok dari system — lihat §5.)

### 4.4 Audio policy Bloom vs stock (beda nyata — Bloom memodifikasi)

`diff` stock vs Bloom `audio_policy_configuration.xml`:

| Item | Stock (OPPO asli) | BloomOS |
|---|---|---|
| `speaker_drc_enabled` | `false` | `true` |
| attachedDevices | + Earpiece, FM Tuner In, Voice Call In | Speaker, Built-In Mic, Built-In Back Mic saja |
| primary output flags | `PRIMARY\|FAST` | `PRIMARY` saja |
| primary output profil | PCM_32_BIT + PCM_16_BIT, 44100/48000 | PCM_16_BIT, 48000 saja |
| `compressed_offload` | TIDAK ADA | ADA (MP3/AAC, 8–48 kHz) |
| primary input | `maxActiveCount="0"` | tanpa atribut itu |
| **Speaker `<gains>`** | **TIDAK ADA** | **ADA: min −8400, max 4000, default 0, step 100 (mB)** |
| Route Speaker | primary output, deep_buffer, FM Tuner In | primary output, deep_buffer, compressed_offload, BT SCO Headset Mic, Telephony Rx |
| Include hearing_aid | tidak | ya |

### 4.5 Mekanisme volume MTK (dari file, bukan tebakan)

- **Tidak ada `mixer_paths*.xml`** di vendor (semua nama yang dicoba
  via debugfs: `File not found`). MTK tidak memakai mixer_paths.
- Volume diatur lewat: `audio_policy_volumes.xml` (kurva normal, contoh
  MUSIC/SPEAKER mengacu ke `DEFAULT_DEVICE_CATEGORY_SPEAKER_VOLUME_CURVE`;
  VOICE_CALL/SPEAKER: `0→−2400, 33→−1600, 66→−800, 100→0` mB;
  RING/SPEAKER: `1→−2970, 33→−2010, 66→−1020, 100→0` mB)
  + `audio_param/Volume_AudioParam.xml` (17.714 byte; tree
  `Common_SPK_INT/LO/HP/NO_ANA`, `step_per_db=4`, `volume_step=255`,
  `play_digi_range_min=-64`, `dec_play_spk_max=180`, nama mixer
  `Headset_PGAL_GAIN` / `Headset_PGAR_GAIN`, dst.)
  + `audio_param/PlaybackVolUI_AudioParam.xml`,
  `PlaybackVolDigi_AudioParam.xml`, `PlaybackVolAna_AudioParam.xml`.
- String di dalam `audio.primary.mt6765.so` (64-bit) membuktikan HAL
  bicara langsung ke kontrol ALSA via tinyalsa:

```
%s(),  mixer_ctl_set_value %ju ms
%s(), mixer_ctl_get_array() failed (error %d)
%s(), can't get mixer control(%s)
%s(), mixerCtrl is NULL!!
%s(), degraded gain of mMasterVolume = %d dB
%s(), Invalid IdxVolume=0x%x, use 3 !!!
%s(), SuperVolume not support! FeatureOn: %d -> %d
%s(), Get PolicyCustomVolume
%s(), gain = %d, spkAnaType = %d, spkLMixerName = %s, spkRMixerName = %s
```

  Artinya: kalau framework mengirim indeks volume yang tidak dikenali
  HAL, HAL jatuh ke nilai tetap (`use 3`) — perilaku ini hanya bisa
  dipastikan lewat logcat di device.

## 5. Temuan: GSI PixelExperience Plus 12.1 (system image)

- File: `PixelExperience_Plus_arm64-ab-vndklite-12.1-20221118-UNOFFICIAL.img.xz`,
  1.363,4 MiB terkompresi → **3.569,2 MiB** tidak terkompresi (`xz -l`).
- **Matriks framework di GSI** (dibaca lewat streaming `xz -dc | grep -a`,
  file `gsi-probe/gsi-matrix-audio.txt`):

| Level matriks | audio | audio.effect | optional |
|---|---|---|---|
| 3 (Android 9) | 4.0 | 4.0 | false |
| 4 (Android 10) | 5.0 | 5.0 | false |
| 5 (Android 11) | 6.0 | 6.0 | false |
| 6 (Android 12) | 6.0, 7.0 | 6.0, 7.0 | false |

  Vendor mendeklarasikan `target-level="3"` → yang berlaku adalah
  matriks level 3 → audio 4.0 **memenuhi syarat**. Matriks level 6
  (6.0/7.0) tidak berlaku untuk vendor ini.
- **System policy config GSI** (`/system/etc/audio_policy_configuration.xml`)
  hanyalah stub:

```xml
<audioPolicyConfiguration version="1.0" xmlns:xi="http://www.w3.org/2001/XInclude">
    <xi:include href="/vendor/etc/audio_policy_volumes.xml"/>
</audioPolicyConfiguration>
```

  Jadi modul audio (primary, mixPort, route, devicePort) sepenuhnya
  mengandalkan `audio_policy_configuration.xml` **vendor**.
- **Init audioserver GSI** (dari stream):

```
service audioserver /system/bin/audioserver
    group audio camera drmrpc media mediadrm net_bt net_bt_admin net_bw_acct wakelock
    onrestart restart vendor.audio-hal
    onrestart restart vendor.audio-hal-4-0-msd
    onrestart restart audio_proxy_service
    onrestart restart vendor.audio-hal-2-0
    onrestart restart audio-hal-2-0
```

  Perhatian: yang di-restart adalah `vendor.audio-hal-4-0-msd`
  (multi-stream decoder), BUKAN `vendor.audio-hal-4-0` (service HAL
  utama dari vendor). Kalau service 4.0 mati, audioserver tidak
  me-restart-nya (rc vendor sendiri bilang restart ditangani
  audioflinger, dan service-nya `oneshot`).
- **Library client HIDL audio di system:** `android.hardware.audio@4.0.so`,
  `@5.0.so`, `@6.0.so`, `@7.0.so` beserta `-util`-nya, dan referensi
  `android.hardware.audio@X.0::IDevicesFactory` untuk 4.0/5.0/6.0/7.0
  (219 kemunculan `android.hardware.audio@` di sampel strings).
  Framework bisa bicara ke HAL 4.0.
- **Library VNDK yang dibutuhkan service audio** (streaming
  `xz -dc | strings | grep`, file `gsi-probe/gsi-vndk-libs2.txt`,
  hitungan kemunculan string):

| Library | Hit di GSI |
|---|---|
| `libhardware.so` | 94 |
| `libmedia_helper.so` | 63 |
| `libtinyalsa.so` | 48 |
| `android.hardware.audio.common@4.0.so` | 43 |
| `libhardware_legacy.so` | 39 |
| `android.hardware.broadcastradio@1.0.so` | 29 |
| `android.hardware.soundtrigger@2.1.so` | 21 |
| `android.hardware.broadcastradio@1.1.so` | 21 |
| `libalsautils.so` | 0 (tidak ada di GSI — tapi ADA di vendor `/lib64`, 68.256 byte) |

  Semua NEEDED service binary + `audio.primary.mt6765.so` terpenuhi
  gabungan GSI VNDK + vendor. **Tidak ada library yang hilang**
  berdasarkan daftar ini. (Catatan: ini bukti keberadaan nama library
  di image, bukan bukti linking runtime berhasil — itu hanya bisa
  dibuktikan lewat logcat linker di device.)

## 6. Temuan: Vendor Patcher OPPO A31 v1.2

File lokal: `~/workspace/user/files/OPPOA31-VendorPatcher_v1.2.zip`
(10 file, total uncompressed 234.119 byte). Isi:

- `META-INF/com/google/android/updater-script` (1.130 byte):

```
ui_print("OPPO A31 Vendor Patch FIX for GSI");
ui_print("This patcher include:");
ui_print("- Enable decryption on TWRP");
ui_print("- Disable keystore and gatekeeper for lockscreen");
ui_print("- Patch EGL file for booting Android 10+ GSI");
mount("ext4", "EMMC", "/dev/block/platform/bootdevice/by-name/vendor", "/vendor");
package_extract_dir("vendor", "/vendor");
delete("/vendor/lib64/hw/gatekeeper.mt6765.so");
delete("/vendor/lib64/hw/keystore.mt6765.so");
delete("/vendor/lib64/hw/gatekeeper.oppo6765_19581.so");
delete("/vendor/lib64/hw/keystore.oppo6765_19581.so");
```

- Yang benar-benar diganti: `vendor/build.prop` (7.029 byte) dan
  `vendor/etc/fstab.mt6765` (4.104 byte). Tidak ada file EGL di dalam
  zip — klaim "Patch EGL file" di `ui_print` **tidak didukung file
  apapun** di dalam zip.
- **Patcher TIDAK menyentuh apapun yang berhubungan dengan audio:**
  tidak ada file `audio*`, `mixer*`, `*policy*`, `*vintf*`, atau
  `*audio*` di dalam zip. Jadi patcher bukan penyebab dan bukan
  perbaikan bug volume.
- `vendor/build.prop` bawaan patcher: fingerprint
  `OPPO/CPH2015/OP4C7D:9/PPR1.180610.011/1572000930:user/release-keys`,
  security patch `2020-03-05`, `ro.product.first_api_level=28`,
  `ro.board.platform=mt6765`, `ro.vendor.mediatek.version.release=
  alps-mp-p0.mp3.tc16sp-V1.265`. (Berbeda tanggal dengan build.prop
  stock A.37 — patcher memakai build.prop dari build stock lain
  yang lebih tua.)

## 7. Kesimpulan: akar masalah paling mungkin

### 7.1 Yang SUDAH terbukti BUKAN penyebab

1. **Versi HAL 4.0 vs 6.0/7.0.** Vendor target-level 3 → matriks level 3
   mensyaratkan audio 4.0 → vendor memenuhi. GSI membawa client 4.0–7.0.
   Tidak ada penolakan VINTF dari sisi versi audio.
2. **Library HAL hilang.** Semua NEEDED terpenuhi (GSI VNDK + vendor).
3. **File audio vendor tidak lengkap.** Service, rc, impl, primary HAL,
   policy config, volume tables, dan param XML semuanya ada.
4. **Patcher merusak audio.** Patcher tidak menyentuh audio sama sekali.
5. **Kurva volume vendor rusak.** Kurva di `audio_policy_volumes.xml`
   normal (0→−2400/−2970 mB, 100→0 mB).

### 7.2 Kandidat penyebab yang tersisa (butuh log device untuk memastikan)

**Kandidat A — service `vendor.audio-hal-4-0` gagal start / crash-loop
di bawah GSI (paling mungkin kalau ternyata TIDAK ADA suara sama sekali).**
Mekanisme: service binary 32-bit + impl 4.0 di-load oleh linker GSI;
kegagalan bisa dari simbol VNDK yang berubah antara VNDK 28 → 32,
penolakan SELinux (sepolicy GSI generik tidak punya aturan vendor OPPO/
MediaTek untuk `/dev/snd/*` dan `/data/vendor/audiohal`), atau
`/dev` node yang tidak dibuat. Kalau ini yang terjadi, gejalanya adalah
**tidak ada suara sama sekali**, dan volume key tetap mengubah angka di UI
(AudioService tidak butuh HAL untuk menampilkan slider).
Pembeda: `adb shell lshal | grep -i audio` kosong + logcat berisi
`linker` / `avc: denied` / `vendor.audio-hal-4-0` crash.

**Kandidat B — HAL jalan, tapi jalur volume tidak tersambung
(paling mungkin kalau suara ADA tapi volume mentok di full).**
Mekanisme: suara diputar lewat `primary output`/`deep_buffer` dengan
gain tetap; perintah volume Android 12 (via `IDevice::setMasterVolume` /
`IStreamOut::setVolume` pada HAL 4.0, atau via device-port gains)
tidak sampai ke kontrol mixer ALSA kernel. Dua fakta file yang mengarah
ke sini:
- Speaker port **stock TIDAK punya `<gains>`** (Bloom menambahkannya:
  min −8400, max 4000, default 0, step 100). Kalau AudioPolicyManager
  Android 12 mengharapkan gain port untuk menerapkan volume, policy
  stock tidak memberi tempat untuk itu — sementara di Android 9
  (ColorOS) volume jalan lewat jalur internal HAL MTK
  (`AudioALSAParamTuner` + `mixer_ctl_set_value`).
- String HAL `Invalid IdxVolume=0x%x, use 3 !!!` menunjukkan HAL punya
  jalur fallback ke indeks volume tetap kalau indeks dari framework
  tidak dikenali — cocok dengan gejala "volume tidak berubah,
  mentok di satu level".
Pembeda: `lshal` menampilkan `IDevicesFactory/default` + logcat
`AudioFlinger`/`AudioPolicyManager` menunjukkan stream aktif, tapi
`setStreamVolume`/`setMasterVolume` tidak mengubah `mixer_ctl`.
**Catatan jujur:** laporan gejala "semua app volumenya full" ambigu —
  bisa berarti (i) suara ada tapi tidak bisa dikecilkan (Kandidat B),
  atau (ii) slider volume mentok di UI padahal tidak ada suara
  (Kandidat A). Keduanya harus dibedakan di device sebelum memilih
  perbaikan.

**Kandidat C — policy config vendor ditolak/diparse sebagian oleh
AudioPolicyManager Android 12.** Pemicu yang terlihat di file:
`primary input maxActiveCount="0"`, flag `FAST` pada primary output,
perangkat `FM Tuner In` / `Voice Call In` yang tidak ada di GSI,
dan tidak adanya `compressed_offload` (sementara framework 12
mengharapkan offload untuk pemutaran media). Kalau APM menolak config,
ia jatuh ke config default tanpa perangkat yang benar → volume dan
routing kacau. Pembeda: logcat `AudioPolicyManager` / `APM::` error
saat boot.

### 7.3 Perbandingan stock vs Bloom — intinya

BloomOS memakai vendor yang **basisnya sama** (cabang MTK identik,
HAL 4.0, target-level 3, policy `halVersion="3.0"`) tapi **sudah
dimodifikasi**: DRC speaker on, Speaker punya `<gains>`, ada
`compressed_offload`, output dibatasi PCM_16_BIT 48 kHz, FM tuner
dihapus. Modifikasi itu persis di area yang relevan dengan volume —
jadi vendor Bloom adalah kandidat perbaikan yang lebih baik daripada
vendor stock untuk dipakai di bawah GSI (lihat §8).

## 8. Jalur perbaikan (urut dari termurah)

### Jalur 1 — Diagnosis runtime di device (TANPA rebuild, ~30 menit; LAKUKAN DULU)

Flash kombinasi yang sekarang dipakai user (GSI PE 12.1 + vendor stock
+ patcher v1.2), boot, lalu:

```
adb shell lshal | grep -i audio
adb shell service check media.audio_policy media.audio_flinger
adb shell dumpsys media.audio_flinger | head -60
adb shell dumpsys media.audio_policy | head -80
adb logcat -b all -d | grep -iE "audio|audioserver|vintf|avc:.*denied|linker" | head -100
adb shell getprop | grep -iE "audio|vintf"
```

- Kalau `lshal` kosong / service crash / ada `avc: denied` → **Kandidat A**,
  lanjut Jalur 2.
- Kalau HAL terdaftar dan stream jalan tapi volume tidak berpengaruh →
  **Kandidat B/C**, lanjut Jalur 3.
- Tes pemisah cepat: `adb shell setenforce 0` (diagnostik saja, jangan
  jadi solusi permanen). Kalau suara/volume langsung jalan → penyebabnya
  SELinux, perbaikannya adalah aturan sepolicy, bukan ganti HAL.
- Tes pemisah kedua: putar audio, lalu `adb shell dumpsys media.audio_flinger`
  lihat apakah ada output `primary output` aktif dan nilai
  `Master volume` berubah saat tombol volume ditekan.

Risiko: hampir nol (hanya baca log). Syarat: device sudah bisa boot GSI
+ adb.

### Jalur 2 — Kalau HAL mati/crash (Kandidat A): shim library / sepolicy

- Cari baris `linker` di logcat → library/simbol apa yang gagal.
  Kalau satu `.so` VNDK tidak ada, salin dari GSI lain / vendor Android
  10–11 ke `/vendor/lib[64]/` lewat OrangeFox (atau Magisk module).
- Kalau `avc: denied` untuk `hal_audio` → tambahkan aturan sepolicy
  (paling gampang dites via Magisk module `sepolicy.rule`; permanennya
  lewat patch vendor `sepolicy` / `vendor/etc/selinux`).
- Kalau service tidak pernah di-start init → periksa apakah init GSI
  membaca `/vendor/etc/init/*.rc` (harusnya ya) dan apakah
  `vendor.audio-hal-4-0` terdaftar: `adb shell service list | grep audio`.
Risiko: sedang. Salah shim bisa bootloop — selalu siapkan backup vendor
(di OrangeFox) sebelum mengubah.

### Jalur 3 — Kalau HAL hidup tapi volume mentok (Kandidat B/C): overlay policy audio

Tanpa rebuild, lewat OrangeFox (mount vendor rw) atau Magisk module,
ganti di `/vendor/etc/`:

1. `audio_policy_configuration.xml` **stock → versi BloomOS**
   (file sudah ada: `bloom-vendor/extracted/audio_policy_configuration.xml`).
   Perubahan yang ikut: Speaker dapat `<gains>` (−8400…4000 mB),
   `compressed_offload` kembali ada, DRC on, output 16-bit/48 kHz.
2. Kalau (1) belum cukup, ganti juga `audio_policy_volumes.xml` dan
   `audio_param/Volume_AudioParam.xml` dengan versi BloomOS.
3. Reboot, tes tombol volume di musik + telepon + alarm.

Risiko: rendah–sedang (file config saja; kalau bootloop, kembalikan
file stock dari backup). Ini jalur yang paling murah untuk gejala
"volume full".

### Jalur 4 — Ganti vendor stock dengan vendor BloomOS di bawah GSI (tes pemisah vendor)

Flash `bloom-vendor/vendor-full.img` (sudah dibuat di sini,
**lolos `e2fsck -n`: `vendor: clean, 2067/70560 files, 187756/282175 blocks`**)
sebagai partisi vendor, lalu GSI + patcher seperti biasa, tes volume.

- Kalau volume jalan → penyebabnya ada di vendor stock
  (policy tanpa gains / DRC off / tanpa offload) → permanenkan dengan
  Jalur 3 atau pakai vendor Bloom.
- Kalau tetap rusak → penyebabnya di sisi framework/GSI atau kernel,
  bukan vendor → lanjut Jalur 5.
Risiko: sedang. Vendor Bloom adalah Android 9 + `eng/test-keys` +
SELinux permissive di build-nya (catatan: permissive itu dari
`boot.img` Bloom, bukan dari vendor — vendor image sendiri tidak
membawa setting SELinux; yang dibawa vendor hanyalah file-file di atas).
Backup vendor stock dulu (image penuh 1.155.788.800 byte).

### Jalur 5 — Turun versi GSI (kalau Jalur 1–4 gagal)

Coba GSI PE 11 (Android 11) atau PE 10 (Android 10) dengan vendor yang
sama. Alasan: framework audio Android 10/11 lebih dekat ke era vendor
(API 28/29), dan `libaudiohal` + AudioPolicyManager-nya lebih toleran
terhadap policy `halVersion="3.0"` + tanpa gains. Catatan: ini BUKAN
karena VINTF (level matriks tetap 3 untuk vendor ini di semua GSI),
melainkan karena perilaku runtime framework yang berbeda.
Risiko: sedang (ganti system image; NoirOS menargetkan PE 12, jadi ini
mundur). Hanya lakukan kalau Jalur 1–4 membuktikan framework 12 yang
bermasalah.

### Jalur 6 — Perbaikan permanen (jangka panjang, untuk NoirOS)

Bangun vendor overlay / device tree sendiri (bukan GSI murni):
vendor berbasis BloomOS (policy + param yang sudah dimodifikasi) +
service audio 4.0 + patch sepolicy untuk GSI 12, diuji dengan
`vts`/`lshal` + skenario volume. Ini yang paling benar secara teknis,
tapi butuh mesin build + iterasi flash — jangan dimulai sebelum
Jalur 1 memastikan kandidatnya.

## 9. Langkah selanjutnya yang paling murah

**Jalur 1 dulu: boot GSI + vendor stock + patcher, ambil 5 perintah log
di atas.** Itu membedakan Kandidat A vs B/C dalam sekali boot dan
menentukan apakah perbaikan berikutnya adalah shim/sepolicy (Jalur 2)
atau overlay policy (Jalur 3). Tanpa log itu, semua perbaikan berikutnya
adalah tebakan.

Kalau tidak sempat logcat, tes termurah kedua adalah **Jalur 4**
(flash `bloom-vendor/vendor-full.img` + GSI, tes tombol volume) —
satu kali flash, hasilnya langsung memisahkan "salah vendor stock"
vs "salah framework".

## 10. Batasan & hal yang TIDAK berhasil diverifikasi

- **Vendor stock tidak bisa direkonstruksi penuh.** Transfer list-nya
  terenkripsi OPPO (`OPPOENCRYPT!`, payload 4016 byte, XOR gagal,
  kunci hanya ada di `update-binary`). File stock yang dikutip di sini
  dibaca lewat content-scan stream `.dat` (awal file terverifikasi
  block-aligned + konten XML utuh), BUKAN lewat image hasil
  `sdat2img`. Daftar isi `/lib/hw` stock tidak bisa dibuat lengkap
  dengan cara ini — yang terkonfirmasi ada di stock hanyalah nama
  `audio.primary.mt6765.so` dan `android.hardware.audio@4.0-impl-mediatek.so`
  (6 kemunculan nama masing-masing di stream) serta file-file yang
  dibaca utuh (manifest, build.prop, audio_policy_configuration).
- **Tidak ada log runtime.** Semua kesimpulan mekanisme (Kandidat A/B/C)
  adalah hipotesis berperingkat dari bukti file; pembuktian butuh device.
- **GSI dibaca lewat streaming, bukan mount.** Bukti GSI (matriks,
  policy stub, init audioserver, daftar VNDK) berasal dari
  `xz -dc | strings/grep` — cukup untuk versi HAL dan keberadaan
  library, tidak cukup untuk memverifikasi isi penuh file config GSI.
- **`libalsautils.so` 0 hit di GSI** dicatat apa adanya (tidak ada di
  GSI, ada di vendor `/lib64`) — bukan bukti masalah, karena library
  itu memang dipasok vendor.
- Gejala persis ("suara ada tapi volume mentok" vs "tidak ada suara,
  slider mentok") belum dibedakan — laporan awal ambigu.

## 11. Daftar file bukti

| File | Isi |
|---|---|
| `~/workspace/scratch/noiros/audio-investigation.md` | Laporan ini |
| `~/workspace/scratch/noiros/sdat2img.py` | Script konversi .dat + transfer.list (bug range sudah diperbaiki) |
| `~/workspace/scratch/noiros/stock_group0.py` | Reader ext4 group-0 untuk `.dat` stock (terbatas — lihat §2) |
| `~/workspace/scratch/noiros/stock-vendor/vendor.new.dat.br` | Vendor stock, brotli (322 MB, asli dari ozip) |
| `~/workspace/scratch/noiros/stock-vendor/vendor.new.dat` | Hasil decompress (764.833.792 byte) |
| `~/workspace/scratch/noiros/stock-vendor/extracted/manifest.xml` | Manifest stock (25.231 byte, audio 4.0) |
| `~/workspace/scratch/noiros/stock-vendor/extracted/build.prop` | Build.prop stock A.37 (6.857 byte) |
| `~/workspace/scratch/noiros/stock-vendor/audio_policy_configuration.xml` | Policy config stock (14.793 byte) |
| `~/workspace/scratch/noiros/bloom-vendor/vendor.img` | Vendor BloomOS hasil sdat2img (782.438.400 byte) |
| `~/workspace/scratch/noiros/bloom-vendor/vendor-full.img` | Vendor BloomOS di-pad ke ukuran partisi (1.155.788.800 byte, e2fsck clean, siap flash) |
| `~/workspace/scratch/noiros/bloom-vendor/extracted/` | build.prop, manifest.xml, audio_policy_configuration.xml, audio_policy_volumes.xml, audio_effects.xml, audio_device.xml, Volume_AudioParam.xml, PlaybackVolUI_AudioParam.xml, audio.primary.mt6765.so, audio-4.0-impl-mediatek.so, audio-4.0-service (+.rc) — semua dari image Bloom |
| `~/workspace/scratch/noiros/bloomos-analysis.md` | Analisis BloomOS sebelumnya (vendor_manifest 4.0 di compatibility.zip — sudah diverifikasi ulang dari image) |
| `~/workspace/scratch/noiros/gsi-probe/gsi-audio-strings.txt` | Sampel strings GSI yang mengandung "audio" (63.480 baris, parsial — stream terpotong saat service restart) |
| `~/workspace/scratch/noiros/gsi-probe/gsi-matrix-audio.txt` | Potongan matriks framework GSI (level 3–6, audio 4.0/5.0/6.0/7.0) |
| `~/workspace/scratch/noiros/gsi-probe/gsi-vndk-libs2.txt` | Hitungan library VNDK di GSI (strings) |
| `~/workspace/scratch/bloomos/PixelExperience_Plus_arm64-ab-vndklite-12.1-20221118-UNOFFICIAL.img.xz` | GSI PE 12.1 (tidak diubah) |
| `~/workspace/scratch/noiros/CPH2015PUEX_11_OTA_0370_all_sJAwjCFSpw7p.ozip` | Stock ROM A.37 (tidak diubah) |
| `~/workspace/scratch/bloomos/BloomOS-1.0-EXPERIMENTAL-OP4C7D-20260702.zip` | BloomOS (tidak diubah) |
| `~/workspace/user/files/OPPOA31-VendorPatcher_v1.2.zip` | Vendor patcher (diperiksa isinya, tidak diubah) |
