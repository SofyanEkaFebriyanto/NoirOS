# Noir Assistant tahap 4 — Laporan uji perangkat (HP OPPO A31)

Tanggal: 2026-11-27, 23:37–23:55 WIB. Penguji: Noir via adb (laptop Sofyan).
APK: `app-debug.apk` 2.658.436 byte, md5 `a1d174d9cd005cc0fcf3caa9db38ac5b`, package `id.noirstudio.assistant.debug`.

## Ringkasan
- Skenario 1 (§14): **3/3 LULUS** — overlay kebuka di Telegram, Chrome, YouTube; aplikasi di belakang tetap utuh; tutup lewat ✕ dan tombol Back jalan.
- Skenario 2 (§14): **sebagian LULUS** — seret + snap ke tepi ✓, sembunyikan via menu long-press ✓, panggil lagi via QS tile ✓. Drag-to-dismiss BELUM terbukti (kemungkinan zona gestur sistem). Posisi tersimpan = posisi pra-snap (bug kecil, kosmetik).
- Service foreground jalan stabil sepanjang tes (startForegroundCount=1, proses pid 1126 hidup terus).

## Detail skenario 1 — tap bubble di 3 aplikasi
| Aplikasi | Hasil |
|---|---|
| Telegram (layar SMS Fee) | Overlay kebuka, pesan offline tampil, avatar + chip Offline + tombol Kirim. Tutup via ✕ → Telegram utuh, bubble balik ke tepi kanan. |
| Chrome (omgvpn.com/ip/) | Overlay kebuka di atas halaman + popup Translate. Tutup via Back → overlay ketutup. |
| YouTube (video jalan) | Overlay kebuka di atas video. |

Catatan: swipe-down dari area pesan TIDAK menutup overlay (swipe itu masuk ke daftar pesan). Tutup yang terbukti: tombol ✕ dan Back.

## Detail skenario 2 — seret, sembunyi, panggil lagi
- **Seret + snap:** seret dari tepi kanan (660,920) ke kiri (100,500) → bubble nempel ke tepi kiri. LULUS.
- **Fade idle:** setelah ±10 detik tidak disentuh, bubble jadi semi-transparan (alpha 0,55). Terlihat di screenshot 23:53. LULUS.
- **Sembunyikan via menu:** long-press (tahan 700ms) → menu muncul (Sembunyikan / Pindah posisi / Pengaturan / Matikan bubble) → tap Sembunyikan → bubble hilang, toast "Bubble disembunyikan. Panggil lagi dari Quick Settings tile." Service tetap jalan. LULUS.
- **Panggil lagi via QS tile:** tile ditambah pakai `cmd statusbar add-tile`, lalu `cmd statusbar click-tile` → bubble muncul lagi. LULUS.
- **Posisi tersimpan:** bubble muncul lagi di tengah-bawah (±330,1480), BUKAN di posisi terakhir yang sudah di-snap ke tepi kiri (60,1500). Penyebab: `onDragEnd` menyimpan `bubbleParams.x` SEGERA setelah `snapBubbleToEdge()` memulai animasi 150ms, jadi yang tersimpan adalah x pra-snap. Bug kecil, kosmetik — bubble tetap berfungsi, seret berikutnya akan snap lagi.
- **Drag-to-dismiss BELUM terbukti:** 4 kali percobaan melepas bubble di area buang bawah-tengah gagal (3x `input swipe`, 1x `sendevent` mentah dari (88,1500) ke (360,1465)). Bubble tidak hilang, malah snap ke tepi. Dugaan kuat: saat bubble parkir di pojok kiri-bawah, sentuhan seret dimakan zona gestur Back sistem (EdgeBackGestureHandler), jadi MOVE tidak sampai ke BubbleView — tap tetap jalan (overlay kebuka), tapi seret tidak. Perlu uji ulang pakai jari asli, atau pertimbangkan: jangan biarkan bubble parkir terlalu dekat ke tepi gestur, atau perbesar area buang. Bukan blocker tahap 4 karena jalur sembunyi via menu jalan.

## Temuan lain saat tes
- **Izin overlay dari adb:** `appops set --uid <package> ...` GAGAL diam-diam (argumen `--uid` butuh UID numerik, bukan nama paket). Yang benar: `appops set id.noirstudio.assistant.debug SYSTEM_ALERT_WINDOW allow` (tanpa `--uid`). Status "Izin overlay: diberikan" di layar setup sempat tampil padahal sistem bilang "Not allowed" — karena grant pertama tadi tidak efektif.
- **Status layar setup ketinggalan:** setelah tap MULAI BUBBLE, teks status masih "Service: berhenti / Bubble: tidak tampil" padahal service sudah jalan (startForegroundCount=1) dan bubble tampil — `refreshStatus()` dipanggil sebelum `onCreate` service selesai. Kosmetik.
- **Koordinat tap:** tombol MULAI BUBBLE ada di y=546–623 (tengah 584), bukan 628 — tap di 628 jatuh di celah antar tombol dan tidak terjadi apa-apa. Pelajaran: selalu cek `uiautomator dump` sebelum tap buta.
- **Layar kunci:** HP sempat terkunci (PIN/pola) — Noir tidak bisa dan tidak boleh membukanya; Sofyan yang buka.
- **Koneksi laptop:** SSH sempat mati total 19:57–23:33 karena VM di-replace (`/root/.ssh/known_hosts` hilang). Perbaiki dengan `ssh -o StrictHostKeyChecking=accept-new laptop` sekali.

## Sisa skenario §14 yang belum diuji di perangkat
- Skenario 3 (mode offline: kirim pesan → balasan offline + antrean outbox) — stub tahap 4, balasan offline sudah tampil di overlay.
- Skenario 4 (timer lokal) — stub tahap 6.
- Skenario 5 (restart HP: bubble muncul lagi setelah boot) — belum diuji, butuh reboot + persetujuan Sofyan.
- Skenario 6 (QS tile toggle dari panel) — tile sudah ditambah; klik via `cmd statusbar click-tile` terbukti, tap manual dari panel belum.
- Skenario 7 (mode fullscreen: bubble sembunyi otomatis saat video/game) — belum diuji; YouTube sempat kebuka tapi video bukan fullscreen penuh.
- Skenario 8 (penggunaan RAM) — belum diukur; proses ±118MB RSS saat tes.

## Kondisi HP setelah tes
Bubble tampil di tengah-bawah layar, service jalan, tile QS terpasang. HP ditinggal dalam keadaan bisa langsung dipakai Sofyan buat coba sendiri.
