# NoirOS Desktop, spek implementasi dan brief prototype shell

Status: referensi visual V2 dikunci Sofyan 23 Desember 2026. Dokumen ini tahap selanjutnya, bukan izin publish, deploy, atau mengganti OS.
Perangkat target: laptop Intel N100, 4 thread, RAM 7,5 GiB, Fedora di eMMC, CapivaOS di HDD HGST. Prototype pertama jalan di Fedora sebagai lapisan shell yang bisa ditutup, bukan pengganti desktop environment dan bukan distro baru.

Referensi visual:
- Lima gambar V2 1600x900: Desktop, Launcher, Control Center, Noir, Hemat Baterai.
- HTML interaktif V2 dari Rancang.
- Yang dipertahankan: dock bawah tengah melayang, motif gerhana Noir, glyph SVG, status teks polos, hierarki berjenjang, tombol primer putih, top bar bersih dengan tanggal dan jam di tengah, logo Noir putih dengan OS ungu.
- Catatan terbuka: titik oranye Rancang dan salmon Gaet masih ada di gambar V2 sebagai identitas tim. Prototype memakai warna identitas tim apa adanya dulu, pemetaan ulang ke palet enam warna Sofyan menunggu keputusan Sofyan, jangan diubah diam-diam.

## 1. Tujuan prototype

Buktikan tiga hal di N100 asli, bukan di mockup:
1. Shell terasa Noir dan enak dipakai harian, bukan macOS kw.
2. Ringan terukur: RAM, CPU idle, dan waktu buka launcher dicatat dari mesin Sofyan.
3. Aman dicoba: satu pintasan keluar, tidak mengubah sesi Fedora, tidak menyentuh CapivaOS, tidak butuh sudo untuk jalan.

Bukan tujuan prototype pertama: kernel baru, distro sendiri, compositor sendiri, kompatibilitas Windows, atau mengganti Fedora. Itu tahap jauh setelah shell terbukti.

## 2. Permukaan dan perilaku

### Desktop
- Top bar: logo NoirOS kiri, tanggal dan jam tengah, status kanan (Wi-Fi, baterai, profil daya, Noir online atau offline jujur).
- Jendela Ruang Noir sebagai permukaan utama contoh: enam agent, keputusan menunggu, fokus hari ini, perangkat. Data contoh wajib berlabel contoh sampai tersambung data asli.
- Dock bawah tengah melayang: aplikasi Sofyan sendiri, indikator aktif biru, tooltip nama, klik membuka atau memfokuskan. Di prototype, klik boleh membuka aplikasi Fedora asli lewat perintah desktop yang sudah ada, tidak membuat aplikasi palsu yang tidak berfungsi.
- Wallpaper motif gerhana Noir, bukan gradasi generik.

### Launcher
- Satu pintu: aplikasi, file, aksi sistem, perintah ke Noir.
- Ketik memfilter per ketikan, panah memilih, Enter menjalankan hasil pertama atau yang dipilih, Esc menutup.
- Hasil perintah Noir dibedakan ungu, hasil aplikasi dan file netral.
- Buka launcher target di bawah 150 ms terasa, diukur di N100, bukan diklaim dari mesin lain.

### Control Center
- Profil perangkat jujur: Intel N100, 4 thread, RAM 7,5 GiB.
- Wi-Fi, Bluetooth, Mode Fokus, brightness, volume, profil daya Hemat, Seimbang, Performa.
- Di prototype, kontrol yang belum tersambung sistem wajib berlabel contoh dan tidak boleh berpura-pura mengubah sistem. Kontrol yang tersambung harus benar-benar bekerja dan terverifikasi.

### Panel Noir
- Quick capture tulis atau ucapkan, clipboard dari HP, notifikasi HP, status sambungan NoirOS HP.
- Semua data contoh berlabel contoh. Quick capture prototype menyimpan lokal dulu, sinkron belakangan.
- Noir adalah bagian OS, bukan aplikasi tempelan: pintasan global membuka panel dari mana saja di dalam shell.

### Hemat Baterai
- Profil Hemat: blur permukaan mati, panel pekat, animasi berhenti, wallpaper meredup, panel agent latar suspend.
- Turun otomatis saat baterai rendah atau suhu naik, penuh lagi saat charger, selalu ada label status jujur dan pilihan Paksa Performa serta Tetap Hemat.
- Seimbang harian, Performa efek penuh selama charger dan suhu aman.

## 3. Token visual V2

Dari HTML V2 Rancang, dipakai apa adanya sebagai titik awal:
- Latar #07080c, bar #0b0c11, jendela #101218, permukaan naik #161923 dan #1c202c.
- Teks #f4f5f7, teks sekunder #a7adbb, teks redup #7c8496.
- Biru #5b8cff untuk fokus, indikator aktif, dan tautan aksi.
- Ungu #8b6cf0 hanya identitas Noir: logo OS, hasil perintah Noir, panel dan bubble Noir.
- Hijau #3ecf7a hanya status bagus. Merah #ff6b5e hanya peringatan dan tombol tutup.
- Tombol primer putih dengan teks gelap. Tanpa emas di mana pun.
- Garis rgba putih 8 sampai 13 persen, radius dan bayangan mengikuti gambar V2, tidak ditambah dekorasi baru tanpa alasan.

## 4. Aturan performa N100, wajib

- Blur dihitung sekali lalu disimpan per wallpaper dan panel, bukan realtime tiap frame. Ini beda antara kaca halus dan kipas berisik di N100.
- Animasi hanya transform dan opacity GPU, pendek dan konsisten, tidak ada animasi layout.
- Panel agent latar suspend, hanya panel aktif dirender penuh, mengikuti RAM 7,5 GiB.
- Target ukur prototype, dicatat apa adanya walau gagal: RAM shell idle di bawah 350 MB, CPU idle di bawah 2 persen satu core, buka launcher di bawah 150 ms, tutup shell instan.
- Angka baterai, jam, notifikasi di mockup adalah data contoh, bukan klaim performa terukur. Klaim hanya dari pengukuran di laptop Sofyan.

## 5. Pilihan basis teknis

Rekomendasi bertahap, jangan lompat:

Tahap A, prototype shell aman, yang dibahas sekarang:
- Aplikasi fullscreen tanpa bingkai di atas sesi Fedora yang sudah jalan, teknologi web dibungkus runtime ringan yang sudah dikenal tim, atau GTK/Qt bila Rakit menilai lebih ringan di N100. Keputusan teknologi final oleh Rakit dengan angka RAM pembanding, bukan selera.
- Jalan sebagai pengguna biasa, tanpa sudo, tanpa mengubah display manager, tanpa autostart permanen sebelum Sofyan setuju.
- Pintasan keluar jelas, misalnya Esc tahan atau tombol keluar di top bar, dan shell mati total tanpa sisa proses.
- Data lokal saja dulu. Sambungan ke hub Ruang Noir dan NoirOS HP tahap berikutnya, dengan gerbang persetujuan Sofyan.

Tahap B, shell harian di Fedora:
- Autostart opsional, pintasan global sistem, kontrol asli Wi-Fi, brightness, volume, baterai lewat antarmuka sistem Fedora.
- Tuning vertikal khusus N100: profil daya, batas efek per suhu dan baterai, suspend panel latar.

Tahap C, NoirOS sebagai sistem:
- Basis Linux custom yang dikurasi untuk satu perangkat Sofyan, layer kompatibilitas Wine atau Proton dan Waydroid dinilai dari kebutuhan nyata, bukan janji kompatibilitas seluas Windows.
- Bukan kernel baru. Efisiensi datang dari kurasi dan tuning vertikal, bukan menulis ulang fondasi.

## 6. Brief prototype untuk Rakit

Tugas: bangun prototype shell Tahap A dari referensi V2, lima permukaan, bisa diklik, jalan di Fedora laptop Sofyan, bisa ditutup bersih.

Wajib:
1. Lima permukaan sesuai spek di atas, label contoh pada semua data yang belum asli.
2. Launcher berfungsi: filter, panah, Enter, Esc. Dock membuka aplikasi asli atau menyatakan belum tersambung dengan jujur, tidak ada tombol mati tanpa keterangan.
3. Profil Hemat benar-benar mematikan blur dan animasi di dalam shell dan meredupkan wallpaper, Seimbang dan Performa mengembalikan.
4. Ukur dan laporkan RAM idle, CPU idle, waktu buka launcher di N100. Screenshot tiap permukaan dari mesin target, bukan dari mesin lain.
5. Satu perintah jalan, satu pintasan keluar, tanpa sudo, tanpa mengubah sesi Fedora.
6. Anti-slop pass sebelum serah terima, tanpa em dash di teks antarmuka.

Dilarang di tahap ini:
- Mengganti desktop environment, display manager, atau autostart permanen.
- Publish, deploy, atau memasang ke CapivaOS.
- Mengubah warna identitas tim atau arah visual V2 tanpa keputusan Sofyan.
- Klaim performa tanpa pengukuran di N100.

Selesai berarti: Sofyan bisa membuka shell, pindah lima permukaan, memakai launcher, mengganti profil daya, lalu keluar dan Fedora kembali persis seperti semula, dengan angka RAM dan CPU terlampir.

## 7. Keputusan yang masih milik Sofyan

- Warna identitas tim oranye dan salmon dipertahankan atau dipetakan ulang ke palet enam warna.
- Teknologi prototype final setelah Rakit memberi angka pembanding.
- Kapan shell boleh autostart dan kapan naik ke Tahap B.
- Publish dan deploy, selalu approve eksplisit terpisah.
