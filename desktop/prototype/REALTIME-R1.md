# R1 real-time NoirOS, pipa stream ke Noir

Perintah Sofyan: "Gas R1 real-time, brief ke Rakit". R1 adalah pipa
stream layar dan suara satu arah dari shell ke Noir, Noir
menarasikan live dari peristiwa stream. Belum ada klik atau ketik
dari Noir, itu R2. R3 aksi mengalir dengan interupsi, R4 menyatu ke
shell.

## Arsitektur

- Pengirim di shell, panel Noir, bagian Real-time ke Noir.
  Tangkapan layar lewat getDisplayMedia. Di Fedora KDE Wayland itu
  portal xdg-desktop-portal ScreenCast plus PipeWire, pemilih layar
  sistem adalah gerbang persetujuan, tidak ada tangkapan diam-diam.
  Mikrofon lewat getUserMedia, suara sistem ikut bila portal dan
  browser memberikannya.
- Transport chunk MediaRecorder WebM, VP8 dan Opus, potongan
  250 ms, video dibatasi 1280x720 15 fps dan 1,2 Mbps, audio
  32 kbps. Chunk di-POST shell ke server lokal, penerima mengambil
  lewat long-poll dan memutar dengan MediaSource, menjaga pemutar
  dekat tepi live. WebRTC dinilai lalu ditunda di R1: ICE dan UDP
  gampang macet di jaringan nyata, dan penerima agent lebih mudah
  mengolah chunk buat narasi dan transkripsi daripada peer browser.
- Penerima Noir di halaman /penerima pada server lokal yang sama.
  Indikator melihat, mendengar, menunggu, berhenti diturunkan dari
  bukti sampai di penerima: frame pertama tampil, suara pertama
  terdengar, bukan dari niat pengirim. Ack penerima balik ke shell,
  indikator top bar tampil selama stream jalan dan klik padanya
  menghentikan stream. Tombol Berhenti di panel juga menghentikan
  perekam dan semua track tangkapan.
- Narasi live penerima disusun dari peristiwa asli stream (sesi
  mulai, frame pertama, suara pertama, berhenti) dan disimpan ke
  catatan sesi. Narasi isi layar oleh model Noir adalah konsumen
  pipa ini tahap berikutnya, belum diklaim ada di R1.
- Catatan sesi tiap aksi di ~/.local/state/noiros/realtime-sesi.jsonl,
  satu baris JSON per aksi: mulai, chunk ringkas, sinyal ack,
  telemetri, narasi, berhenti. Tidak memuat token, isi layar, atau
  isi suara.
- Saat stream mati tidak ada perekam, tidak ada peer, tidak ada
  polling. Modul server hanya state kecil dan buffer chunk dibatasi
  12 MB selama sesi, jadi idle shell tidak membengkak dari R1.

## Token penerima

Token tidak masuk repo, paket, atau chat. Buat file lokal pengguna:

```sh
mkdir -p ~/.config/noiros
cat > ~/.config/noiros/realtime.env <<'EOF2'
REALTIME_TOKEN=<token khusus penerima, buat sendiri>
EOF2
chmod 600 ~/.config/noiros/realtime.env
```

Tanpa file itu endpoint penerima mati dan shell menyatakan
penerima belum diatur. Izin bukan 600 diperingatkan di shell.

## Jalan di N100

1. Jalankan shell seperti biasa: ./jalankan.sh
2. Buka halaman penerima di browser kedua atau perangkat di LAN
   yang bisa menjangkau server lokal, alamat /penerima pada URL
   shell, isi token penerima, klik Sambung sebagai Noir. Server
   bind 127.0.0.1, jadi penerima di perangkat lain butuh tunnel
   atau perubahan bind yang disetujui Sofyan dulu, belum dibangun.
3. Di shell buka panel Noir (Alt+N), pilih Layar dan Mikrofon,
   klik Mulai stream, pilih layar di pemilih layar sistem.
4. Indikator berubah Menunggu lalu Noir melihat atau Noir
   mendengar sesudah ack penerima. Berhenti lewat tombol Berhenti
   di panel atau pill top bar.

## Latensi, cara ukur dan target

Target respons pertama di bawah 1 detik, dicatat apa adanya walau
gagal. Yang diukur shell: waktu dari klik Mulai stream sampai ack
frame atau audio pertama dari penerima, ditampilkan di panel dan
tersimpan di catatan sesi sebagai respons_pertama_ms. Penerima
mengukur umur chunk pertama dari cap waktu kirim shell. Waktu kirim
chunk berkala dicatat sebagai rtt_ms telemetri. Di N100 ulangi
mulai dan berhenti tiga kali, ambil median respons pertama, dan
laporkan bersama PSS shell saat stream jalan dan saat mati.

Angka pembanding lokal mesin Rakit, mock canvas dan osilator,
bukan N100: respons pertama sekitar 330 sampai 385 ms, kirim chunk
sekitar 3 sampai 4 ms. Lihat tests/test_realtime_r1.py.

## Belum teruji di N100

Portal ScreenCast KDE Wayland asli dan pemilih layarnya, suara
sistem dari portal, mikrofon asli, beban encode VP8 720p15 di CPU
N100 dan dampaknya ke PSS median 323,9 MB serta CPU, latensi
ujung ke ujung di jaringan nyata, penerima di perangkat lain
(bind masih 127.0.0.1), dan narasi isi layar oleh Noir. Semua itu
uji target, bukan klaim R1.

## Urutan berikutnya

Sesudah R1 teruji di N100: koneksi Ruang Noir full dipakai shell,
lalu build v0.1.0. R2 aksi per persetujuan sesudah pipa terbukti.
