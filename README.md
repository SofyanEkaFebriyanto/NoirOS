# NoirOS

Sistem operasi personal Sofyan Eka Febriyanto. Satu nama, dua perangkat.

## a31/ - NoirOS untuk OPPO A31 (CPH2015, Helio P35)

Basis PixelExperience 12.1 GSI yang dimodifikasi: branding Noir, Noir Assistant
sebagai aplikasi sistem, boot animation pixel Noir, recovery OrangeFox, dan
modul Magisk pendamping.

- `a31/assistant/` - source Noir Assistant (Kotlin native, bubble melayang,
  overlay chat, quick capture, QS tile)
- `a31/modules/` - modul Magisk: audio fix, zram, branding, freeform
- `a31/bootanimation/` - script pembuat boot animation v2
- `a31/docs/` - spek v1, laporan investigasi audio, inspeksi GSI, catatan port
- `a31/hakios-port/` - port HakiOS/XNU ke MT6765: board cph2015, soc mt6765,
  dan patch loader/kernel (backup-GPT eMMC, chainboot header v1, marker ramoops)

Image sistem, ROM stok, dan biner pihak ketiga tidak masuk repo.

## desktop/ - NoirOS Desktop untuk laptop N100

Basis Linux custom yang dituning vertikal khusus satu perangkat: fleksibel dan
ringan seperti Linux, personal dan efisien seperti macOS, kompatibilitas seluas
mungkin lewat Wine/Proton dan Waydroid. Prototype shell Tahap A sedang dibangun.

- `desktop/docs/` - spek implementasi dan brief prototype shell

## Warna

Hitam fondasi, putih teks, biru aksi, ungu identitas Noir, hijau status bagus,
merah peringatan. Tanpa emas.
