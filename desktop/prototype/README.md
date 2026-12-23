# NoirOS prototype shell, Tahap A

Prototype lima permukaan (Desktop, Launcher, Control Center, Panel
Noir, Hemat Baterai) dari referensi visual V2 Rancang, sesuai spek
implementasi Noir 23 Desember 2026. Jalan di atas sesi Fedora yang
sudah ada sebagai lapisan yang bisa ditutup bersih. Bukan pengganti
desktop environment, bukan distro, tidak menyentuh CapivaOS.

## Jalan dan keluar

Satu perintah, tanpa sudo:

```sh
./jalankan.sh
```

Shell terbuka fullscreen di browser yang ditemukan (Chromium dengan
mode app, atau Firefox kiosk), profil browser terpisah di
`~/.cache/noiros-prototype/` supaya sesi browser harian tidak
tersentuh. Keluar lewat tombol Keluar di top bar atau Ctrl+Q di
dalam shell. Browser dan server lokal mati total, Fedora kembali
persis seperti semula. Tidak ada autostart.

Pintasan di dalam shell: Ctrl+K launcher, Alt+N panel Noir, Esc
menutup permukaan, panah dan Enter di launcher.

## Ukur di laptop N100

Saat shell terbuka dan diam:

```sh
./ukur.sh
```

Mengukur RAM idle (RSS server plus pohon proses browser) dan CPU
idle sampling 10 detik dari `/proc`. Waktu buka launcher diukur
shell sendiri tiap dibuka, tampil di kaki launcher dan Control
Center, tercatat ke `~/.cache/noiros-prototype/ukur.jsonl`.
Target spek: RAM idle di bawah 350 MB, CPU idle di bawah 2 persen
satu core, launcher di bawah 150 ms. Angka dicatat apa adanya walau
gagal. Klaim performa hanya dari pengukuran di N100.

## Teknologi dan alasan

HTML, CSS, JavaScript satu file (`shell/index.html`, nol build, nol
dependensi) plus bridge Python stdlib (`server.py`, bind 127.0.0.1)
yang membuka aplikasi Fedora asli dari dock dan launcher lewat
whitelist perintah, dan membaca baterai serta Wi-Fi asli bila
terbaca. Yang tidak terbaca tampil berlabel contoh, tidak berpura
pura.

Electron ditolak: runtime-nya sendiri ratusan MB, target RAM idle
350 MB tidak masuk akal. Tauri kandidat Tahap B, tetapi butuh
WebKitGTK dan build Rust di perangkat target yang belum terbukti
ada di N100 Sofyan. Angka RAM pembanding di mesin Rakit ada di
LAPORAN-UKUR.md, berlabel bukan N100. Keputusan teknologi final
setelah angka N100 masuk, milik Sofyan.

## Yang berfungsi dan yang contoh

Berfungsi penuh di shell: launcher filter, panah, Enter, Esc;
perintah Noir tersimpan sebagai quick capture lokal; profil daya
Hemat mematikan blur dan animasi serta meredupkan wallpaper,
Seimbang dan Performa mengembalikan; quick capture simpan dan hapus
lokal; dock Terminal, File, Browser, Kode, Pengaturan membuka
aplikasi asli lewat whitelist, atau memberi keterangan jujur bila
perintahnya tidak ditemukan; jam dan tanggal asli; baterai dan
Wi-Fi asli bila terbaca server.

Berlabel contoh: data agent Ruang Noir, keputusan menunggu, fokus
hari ini, saklar Wi-Fi dan Bluetooth, slider brightness dan volume,
clipboard dan notifikasi HP, entri file di launcher. Noir belum
tersambung ke hub, itu tahap berikutnya dengan gerbang persetujuan
Sofyan.

## Warna

Token V2 apa adanya. Titik warna agent adalah identitas tim,
termasuk oranye Rancang dan salmon Gaet, dipertahankan sampai
Sofyan memutuskan pemetaan ulang. Tanpa emas di mana pun.

## Tes

`tests/test_shell.py` menjalankan shell di Chromium headless
1600x900, menguji launcher, profil Hemat, quick capture, dock, dan
mengambil screenshot lima permukaan ke `screenshots/`. Screenshot
itu dari mesin Rakit untuk bukti fungsi, bukan pengganti screenshot
dari N100 yang diminta spek.
