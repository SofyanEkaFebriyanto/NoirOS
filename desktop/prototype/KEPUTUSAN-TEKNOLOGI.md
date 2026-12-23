# Keputusan teknologi NoirOS shell, Tahap B

Status: rekomendasi Rakit dengan angka, belum dikunci. Penguncian
final milik Sofyan sesudah jalur ukur Tauri di N100 dijalankan atau
Sofyan memutuskan tidak perlu.

## Angka yang sudah ada

Chrome app mode di N100 asli Sofyan, Fedora KDE Plasma Wayland, diuji
Noir langsung 23 Desember 2026:

| Ukuran | Hasil N100 | Target spek |
| --- | --- | --- |
| PSS idle | 308,7 MB lalu 280,2 MB setelah tenang | di bawah 350 MB |
| CPU idle | 0,10 persen setelah tenang, spike awal 13,85 persen tercatat | di bawah 2 persen |
| Buka launcher Ctrl+K | 40 ms | di bawah 150 ms |
| Baterai dan Wi-Fi | terbaca asli | asli, bukan contoh |

Pembanding mesin Rakit Tahap A: PSS total 229,5 MB, launcher 55 ms,
beban shell sendiri sekitar 51 MB RSS di atas browser kosong. Yang
berat adalah runtime browser, bukan shell-nya.

## Tauri WebKitGTK

Belum terukur. Di mesin Rakit toolchain tidak ada, terverifikasi
23 Desember 2026 dengan tauri-ukur/cek-tauri.sh: cargo dan rustc
tidak ditemukan, pkg-config tidak menemukan gtk+-3.0 dan
webkit2gtk-4.1. Jadi tidak ada angka Tauri yang bisa diklaim dari
sini, dan mengarang angka pembanding dilarang spek.

Jalur ukur di N100:

1. Jalankan ./tauri-ukur/cek-tauri.sh di laptop. Script hanya
   membaca, tidak memasang apa pun.
2. Bila belum siap, paket pengembang Fedora biasanya cargo, rust,
   gtk3-devel, webkit2gtk4.1-devel. Memasangnya keputusan Sofyan,
   bukan langkah otomatis.
3. Bangun jendela Tauri minimal yang memuat shell/index.html yang
   sama persis, tanpa fitur tambahan, supaya perbandingannya adil.
4. Ukur dengan cara yang sama seperti Chrome: PSS idle setelah
   tenang, CPU idle, waktu buka launcher, di mesin dan sesi yang
   sama.

## Rekomendasi

Tetap Chrome app mode untuk shell harian Tahap B. Alasannya angka,
bukan selera: 280,2 MB PSS sudah di bawah target 350 MB dengan ruang
sekitar 70 MB, CPU idle 0,10 persen, launcher 40 ms, dan jalurnya
sudah terbukti di N100 asli termasuk baterai dan Wi-Fi asli.

Pindah ke Tauri hanya layak bila pengukuran N100 menunjukkan hemat
PSS sekurang kurangnya 80 MB dibanding 280,2 MB, launcher tetap di
bawah 150 ms, dan tidak ada regresi Wayland atau input. Di bawah
hemat itu, biaya migrasi dan risiko WebKitGTK tidak sebanding dengan
hasilnya di RAM 7,5 GiB.

Electron tetap ditolak: runtime-nya sendiri ratusan MB, target
350 MB tidak masuk akal.
