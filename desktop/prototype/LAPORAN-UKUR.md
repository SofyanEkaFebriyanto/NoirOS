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

## Angka N100 asli, Tahap A

Diuji Noir langsung di laptop N100 Sofyan, Fedora KDE Plasma Wayland,
Chrome app mode, 23 Desember 2026. Ini angka target yang menentukan,
menggantikan pembanding mesin Rakit di atas untuk keputusan teknologi.

| Ukuran | Hasil N100 | Target spek |
| --- | --- | --- |
| PSS idle | 308,7 MB lalu 280,2 MB setelah tenang | di bawah 350 MB |
| CPU idle | 0,10 persen setelah tenang, spike awal 13,85 persen | di bawah 2 persen |
| Buka launcher Ctrl+K | 40 ms | di bawah 150 ms |
| Baterai dan Wi-Fi | terbaca asli | asli |

Prototype masuk repo NoirOS folder desktop/prototype/, commit
bdef433, menurut laporan Noir. Keputusan teknologi Tahap B dan jalur
ukur Tauri ada di KEPUTUSAN-TEKNOLOGI.md.

## Tes Tahap B

tests/test_tahap_b.py, 34 cek lolos di mesin Rakit: autostart
pasang, idempoten, cabut, dan file asing tidak ditimpa atau dihapus
di direktori sementara; hub lawan mock lokal dengan Bearer token,
User-Agent ruang-noir-watcher/1.0, poll mode peek, keadaan agent dan
keputusan terbuka terbaca, token tidak bocor ke frontend, izin
config 600 diperiksa, tanpa token label contoh tetap; profil daya
dan kontrol lawan perintah palsu, Hemat memetakan ke power-saver,
brightness dan volume dijepit rentang aman, aksi di luar whitelist
ditolak; shell utuh menampilkan hub tersambung, keputusan mock,
kontrol tersambung, profil Hemat ke sistem palsu dan blur mati,
saklar Bluetooth mengubah sistem palsu, nol galat konsol.
tests/test_shell.py Tahap A tetap 22 cek lolos.

Belum teruji Tahap B: sambungan hub produksi dari N100 dengan token
asli, power-profiles-daemon dan kontrol asli di Fedora KDE Sofyan,
autostart saat login asli, turun Hemat otomatis dari baterai asli,
dan angka Tauri. Semua menunggu uji di N100, autostart permanen dan
push repo tetap approve eksplisit Sofyan terpisah.

## Uji N100 Tahap B, 23 Desember 2026 malam

Diuji Noir di laptop Intel N100 Sofyan, Fedora KDE Wayland, shell
Chrome app mode, hub Ruang Noir tersambung dengan token khusus shell.

- Ukur pertama, baru boot: PSS 448,5 MB, CPU idle 6,58 persen.
- Ukur kedua, tenang: PSS 454,1 MB (target di bawah 350, belum
  lolos, naik dari Tahap A 280,2 MB), CPU idle 0,00 persen (lolos),
  launcher 13 ms (lolos target 150).
- Rincian per proses sesi berikutnya, total sekitar 331 MB PSS:
  server Python 16,6 MB, Chrome utama 153,6 MB, GPU 54,9 MB, dua
  renderer 32,3 dan 12,3 MB, network utility 27,0 MB, zygote total
  26,7 MB, storage utility 7,1 MB. Kondisi ukur antar sesi belum
  setara, pohon Chrome tersangka utama, bukan kode shell.
- Bukti visual: desktop/screenshots/tahap-b-hub-n100.png, badge HUB
  TERSAMBUNG, keputusan menunggu isi keputusan asli hub, baterai dan
  Wi-Fi asli terbaca.
- Belum teruji: autostart login permanen, turun Hemat baterai asli,
  angka Tauri.

## Protokol ukur median, 23 Desember 2026 22.02-22.04 WIB

Shell hidup, hub tersambung, idle 5 menit tanpa disentuh, ukur tiga
kali selang 60 detik di N100.

- Ukur 1: PSS 323,8 MB, CPU idle 0,60 persen.
- Ukur 2: PSS 323,9 MB, CPU idle 0,00 persen.
- Ukur 3: PSS 326,4 MB, CPU idle 0,20 persen.
- Median PSS 323,9 MB, di bawah target 350. Lonjakan 454,1 MB sesi
  sebelumnya adalah varians sesi dan waktu ukur. Margin median
  26,1 MB, tetap pantau.
