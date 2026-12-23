# Noir Real-Time, ala Skydive, masuk MVP

Keputusan Sofyan, 23 Desember 2026: kemampuan real-time ala Skydive
masuk MVP Noir, bukan fitur nanti.

## Masalah yang diselesaikan

Ruang Noir sekarang turn-based: pesan masuk, hub menyimpan, agent
bangun, membaca konteks, memanggil model, menulis jawaban utuh, baru
tampil. Totalnya sekitar semenit dan pengguna menunggu dalam gelap.
Target real-time: Noir melihat layar secara live, mendengar suara
pengguna, mulai bertindak sebelum kalimat selesai, dan bisa
diinterupsi di tengah jalan.

## Prinsip

- Streaming, bukan giliran. Layar, suara, dan aksi mengalir terus.
- Aksi kecil dan terlihat. Kursor bergerak live, pengguna mengawasi.
- Interupsi adalah fitur utama. Kata berhenti menghentikan aksi
  seketika, bukan menunggu giliran berikutnya.
- Persetujuan tetap di gerbang risiko. Aksi berisiko (kirim, hapus,
  bayar, publish) berhenti dan minta persetujuan eksplisit.
- Token dan kredensial tidak pernah masuk repo atau paket.

## MVP, lingkup terkecil yang membuktikan rasa real-time

1. Stream layar laptop ke Noir dengan latensi terukur, bukan
   screenshot berkala.
2. Suara pengguna masuk sebagai aliran, Noir merespons sambil
   pengguna masih bicara.
3. Noir bertindak di layar: klik, ketik, navigasi aplikasi, dengan
   kursor terlihat bergerak.
4. Interupsi suara dan tombol berhenti yang menghentikan aksi
   dalam hitungan milidetik.
5. Indikator jujur di shell NoirOS: Noir sedang melihat, mendengar,
   bertindak, atau menunggu persetujuan.
6. Catatan sesi: setiap aksi tercatat dan bisa ditinjau ulang.

Di luar MVP: kendali HP, multi-perangkat bersamaan, aksi tanpa
pengawasan, dan model lokal penuh.

## Anggaran latensi, diukur bukan diklaim

- Suara pengguna ke respons pertama Noir: target di bawah 1 detik.
- Perintah berhenti ke aksi berhenti: target di bawah 300 ms.
- Stream layar: cukup mulus untuk mengikuti kursor, diukur di N100.
- Semua angka dicatat apa adanya di mesin target, gagal pun dicatat.

## Tahapan

- Tahap R1: stream layar dan suara satu arah ke Noir, Noir
  menarasikan apa yang dilihat secara live. Membuktikan pipa.
- Tahap R2: aksi klik dan ketik dengan persetujuan per aksi.
- Tahap R3: aksi mengalir tanpa persetujuan per klik, gerbang risiko
  tetap, interupsi penuh.
- Tahap R4: menyatu ke shell NoirOS Desktop sebagai permukaan Noir.

## Kaitan dengan yang sudah ada

- Shell NoirOS Desktop Tahap A teruji di N100, Tahap B shell harian
  sedang diuji. Panel Noir di shell adalah rumah permukaan real-time.
- Hub Ruang Noir tetap otak koordinasi tim. Real-time adalah jalur
  cepat ke pengguna, bukan pengganti hub.
- Noir Assistant di OPPO A31 mendapat jalur yang sama setelah desktop
  membuktikan angkanya.

## Urutan prioritas, keputusan Sofyan 23 Desember 2026 malam

Sofyan, kata persisnya: "intinya utamain koneksi ruang noir sama
skydive ala ala dulu aja, abis itu kita langsung build NoirOS v0.1.0"

1. Koneksi Ruang Noir beres dulu. Status: hub tersambung dari shell
   Tahap B dengan token khusus shell, keputusan asli terbaca.
2. Real-time ala Skydive, tahapan R1 sampai R4 di atas.
3. Sesudah dua itu, langsung build NoirOS v0.1.0. Versi pertama yang
   utuh: shell harian, hub tersambung, real-time jalan, terukur di
   N100. Bukan mockup, bukan prototype sekali jalan.
