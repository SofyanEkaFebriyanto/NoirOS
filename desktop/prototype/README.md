# NoirOS shell, Tahap B

Shell lima permukaan (Desktop, Launcher, Control Center, Panel Noir,
Hemat Baterai) dari referensi visual V2 Rancang. Tahap A terbukti di
N100 asli Sofyan (Fedora KDE Plasma Wayland, Chrome app mode, PSS idle
280,2 MB, CPU idle 0,10 persen, launcher 40 ms). Tahap B menyambungkan
shell ke hub Ruang Noir, profil daya sistem, dan kontrol Fedora asli,
plus autostart opsional yang bisa dicabut bersih. KDE Plasma tetap
fallback utuh, CapivaOS tidak disentuh, bukan distro, bukan pengganti
desktop environment.

## Jalan dan keluar

Satu perintah, tanpa sudo:

```sh
./jalankan.sh
```

Shell terbuka fullscreen di browser yang ditemukan (Chromium atau
Chrome mode app, atau Firefox kiosk), profil browser terpisah di
`~/.cache/noiros-prototype/`. Keluar lewat tombol Keluar di top bar
atau Ctrl+Q. Browser dan server lokal mati total.

Pintasan di dalam shell: Windows+Space (Super+Space) launcher, Alt+N panel Noir, Esc
menutup permukaan, panah dan Enter di launcher. Pintasan global
sistem: ikat tombol pilihan di Pengaturan KDE ke `buka-shell.sh`
(script itu tidak membuka dobel bila shell sudah jalan).

## Autostart saat login, opsional

Belum terpasang dan tidak dipasang otomatis. Memasang autostart
permanen di laptop adalah gerbang approve Sofyan terpisah.

```sh
./pasang-autostart.sh   # satu file .desktop di ~/.config/autostart/
./cabut-autostart.sh    # cabut bersih satu langkah
```

Tanpa sudo, jeda 3 detik sesudah login supaya sesi KDE selesai naik.
File autostart yang bukan buatan script ini tidak ditimpa dan tidak
dihapus. Login berikutnya sesudah dicabut kembali seperti semula.

## Sambungan hub Ruang Noir

Status agent dan keputusan menunggu dibaca asli dari hub bila token
diatur di file lokal pengguna di luar repo dan paket:

```sh
mkdir -p ~/.config/noiros
cat > ~/.config/noiros/hub.env <<'EOF'
HUB_URL=https://ruang.sefy.my.id
HUB_TOKEN=<token agent>
EOF
chmod 600 ~/.config/noiros/hub.env
```

Token dibaca server lokal saja, tidak pernah sampai ke halaman shell,
tidak dicatat di log, tidak ada di repo. Permintaan memakai Bearer
token dan User-Agent non-default, poll mode peek sehingga cursor
watcher mana pun tidak digeser. Tanpa file itu shell tetap jalan
dengan data berlabel contoh. Izin file yang bukan 600 diperingatkan
di shell. Quick capture masih simpan lokal, sinkron catatan ke hub
belum dibangun dan dinyatakan begitu di shell.

## Profil daya dan kontrol sistem

Profil Hemat, Seimbang, Performa berlaku di shell dan, bila
power-profiles-daemon terbaca lewat powerprofilesctl, di sistem
Fedora juga (power-saver, balanced, performance), tanpa sudo. PL1
timer dan batas daya firmware tidak disentuh. Hemat tetap mematikan
blur dan animasi serta meredupkan wallpaper. Shell turun ke Hemat
sendiri saat baterai asli 20 persen ke bawah dan tidak mengisi, lalu
kembali ke Seimbang saat charger masuk; pilihan manual menang sampai
kondisi baterai berubah kelas.

Kontrol Control Center asli bila perintahnya ada: Wi-Fi lewat nmcli,
Bluetooth lewat bluetoothctl, brightness lewat brightnessctl, volume
lewat wpctl atau pactl. Yang perintahnya tidak ditemukan tampil
berlabel contoh dan hasilnya dilaporkan jujur, tidak berpura-pura
mengubah sistem.

## Ukur di laptop N100

Saat shell terbuka dan diam:

```sh
./ukur.sh
```

Target spek: RAM idle di bawah 350 MB, CPU idle di bawah 2 persen
satu core, launcher di bawah 150 ms. Angka Tahap A di N100 dan
keputusan teknologi ada di LAPORAN-UKUR.md dan
KEPUTUSAN-TEKNOLOGI.md. Rekomendasi: tetap Chrome app mode, Tauri
hanya bila pengukuran N100 hemat PSS sekurang kurangnya 80 MB.
Cek kesiapan Tauri tanpa memasang apa pun: `./tauri-ukur/cek-tauri.sh`.

## Real-time R1 ke Noir

Stream layar dan suara satu arah dari panel Noir ke penerima Noir,
indikator melihat, mendengar, menunggu, berhenti dari ack penerima,
tombol berhenti di panel dan top bar, catatan sesi lokal, latensi
respons pertama terukur. Token penerima dari
~/.config/noiros/realtime.env izin 600 di luar repo. Arsitektur,
cara jalan di N100, dan batasnya di REALTIME-R1.md. Belum ada klik
atau ketik dari Noir, itu R2.

## Warna

Token V2 apa adanya. Titik warna agent adalah identitas tim,
termasuk oranye Rancang dan salmon Gaet, dipertahankan sampai Sofyan
memutuskan pemetaan ulang. Tanpa emas di mana pun.

## Tes

```sh
python3 tests/test_shell.py     # butuh Playwright, 22 cek Tahap A
python3 tests/test_tahap_b.py   # 34 cek Tahap B
python3 tests/test_realtime_r1.py  # 32 cek R1, mock lokal
```

Tes Tahap B memakai mock hub lokal, perintah sistem palsu di PATH,
dan direktori autostart sementara. Tidak menyentuh hub produksi,
autostart pengguna, atau sistem asli. Screenshot 07 sampai 09 dari
mesin Rakit dengan mock, bukan dari N100.
