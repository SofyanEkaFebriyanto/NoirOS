# Laporan ukur prototype NoirOS Tahap A

Diukur 23 Desember 2026 di mesin Rakit (VM 4 core, RAM 8 GB,
Chromium headless shell Playwright). Ini pembanding awal untuk
keputusan teknologi, bukan klaim performa N100. Klaim final hanya
dari pengukuran di laptop Sofyan dengan ukur.sh.

## Angka

| Ukuran | Hasil | Target spek |
| --- | --- | --- |
| PSS total shell plus server, launcher terbuka | 229,5 MB | di bawah 350 MB |
| RSS total shell plus server | 470,4 MB | RSS menghitung halaman bersama berulang di 6 proses browser, PSS yang adil |
| RSS Chromium halaman kosong | 398,4 MB | baseline runtime |
| Selisih RSS shell desktop di atas kosong | +50,6 MB | beban shell sendiri |
| RSS server.py | 21,4 MB | bridge Python stdlib |
| Waktu buka launcher | 55 ms | di bawah 150 ms |
| CPU idle | belum diukur di mesin ini | di bawah 2 persen satu core, ukur.sh di N100 |

## Bacaan

Beban shell sendiri kecil, sekitar 51 MB RSS di atas runtime
browser kosong. Yang berat adalah runtime browsernya. PSS total
229,5 MB masih di bawah target 350 MB di mesin ini, tetapi browser
Fedora asli (Firefox atau Chromium penuh) bisa berbeda dari
headless shell Playwright, jadi angka N100 yang menentukan.

Bila di N100 PSS melewati 350 MB, urutan jalan keluarnya: Firefox
kiosk lawan Chromium app diukur dua duanya, lalu Tauri dengan
WebKitGTK bila tersedia di Fedora Sofyan, terakhir GTK murni.
Electron tetap ditolak, runtime-nya sendiri ratusan MB.

## Tes fungsi

tests/test_shell.py, 22 cek lolos, nol galat konsol: enam agent dan
label contoh, jam asli, launcher Ctrl+K dengan waktu buka terukur,
filter per ketikan, perintah Noir ungu teratas, panah atas bawah,
Enter menjalankan hasil terpilih, Esc menutup, panel Noir Alt+N,
quick capture simpan lokal, permukaan Hemat, profil Hemat mematikan
blur (backdrop-filter blur 18px menjadi none), menghentikan animasi,
meredupkan wallpaper (opacity 0,32), Performa mengembalikan blur,
dock Terminal memberi keterangan jujur saat perintah tidak ditemukan
di mesin ini, kartu agent memberi keterangan belum tersambung,
saklar contoh mengubah state.

Screenshot lima permukaan plus Hemat aktif di screenshots/,
1600x900, dari mesin Rakit. Jam di screenshot menunjukkan UTC
mesin Rakit, di N100 jam lokal Fedora yang tampil.

## Belum teruji

Jalan di Fedora N100 asli, membuka aplikasi Fedora asli dari dock
(di mesin ini perintahnya tidak ada, jalur keterangannya yang
terbukti), baterai dan Wi-Fi asli (mesin ini tidak punya, label
contoh yang terbukti), CPU idle, screenshot dari mesin target,
rasa pakai harian. Semua itu menunggu Sofyan menjalankan
./jalankan.sh lalu ./ukur.sh di N100.

## Ukur di N100 asli, 23 Desember 2026

Diuji langsung di laptop Sofyan (Fedora, KDE Plasma Wayland, Chrome
app mode, profil terpisah). Shell jalan sebagai lapisan di atas sesi
Fedora, ditutup bersih tanpa mengubah sistem.

| Ukuran | Hasil N100 | Target spek |
| --- | --- | --- |
| PSS total shell plus server, ukur 1 | 308,7 MB | di bawah 350 MB |
| PSS total shell plus server, ukur 2 | 280,2 MB | di bawah 350 MB |
| CPU idle ukur 1 (spike awal browser) | 13,85 persen | di bawah 2 persen |
| CPU idle ukur 2 (setelah tenang) | 0,10 persen | di bawah 2 persen |
| Waktu buka launcher Ctrl+K | 40 ms | di bawah 150 ms |

Baterai dan Wi-Fi terbaca asli dari perangkat (baterai 100 persen,
SSID terbaca di top bar). Screenshot launcher dari mesin target ada
di desktop/screenshots/launcher-n100.png.
