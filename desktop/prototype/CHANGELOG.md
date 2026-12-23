# NoirOS 0.1.0

Rilis utuh pertama shell NoirOS buat N100 Fedora KDE Plasma Wayland.

## Isi
- Shell harian: desktop, launcher Windows+Space, control center, panel Noir, Hemat Baterai.
- Ruang Noir full: chat hub, tugas, approve keputusan dari shell dengan scope decisions:approve, notifikasi.
- Real-time R1: stream layar dan suara satu arah ke penerima Noir, indikator jujur, narasi hidup.
- Hub tersambung token khusus shell di ~/.config/noiros/hub.env izin 600.

## Bukti N100
- Tahap A PSS idle 280,2 MB, CPU 0,10 persen, launcher 40 ms.
- Median idle PSS 323,9 MB di bawah target 350.
- R1 respons pertama median 354 ms di bawah 1 detik.
- Windows+Space lolos, kirim pesan lolos, approve keputusan test id 1 resolved chosen Approve chosen_by shell.

## Belum
- Publish, deploy, autostart permanen, kunci teknologi menunggu approve eksplisit Sofyan.
- Tauri belum terukur, pindah hanya bila hemat PSS minimal 80 MB.
- Klik dan ketik real-time R2 belum.
