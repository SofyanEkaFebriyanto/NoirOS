# Uji NoirOS Tahap B di N100

Urutan aman, tanpa sudo. Autostart permanen belum dipasang di langkah ini,
itu gerbang approve terpisah.

1. Ekstrak paket, masuk foldernya.

   ```sh
   tar -xzf noiros-prototype-tahap-b.tar.gz
   cd noiros-prototype
   ```

2. Isi token khusus shell sesuai keputusan Pilihan 1. Token asli diisi
   sendiri di laptop, jangan lewat chat, jangan masuk folder paket.

   ```sh
   mkdir -p ~/.config/noiros
   nano ~/.config/noiros/hub.env
   chmod 600 ~/.config/noiros/hub.env
   ```

   Isi file: baris `HUB_URL=https://ruang.sefy.my.id` dan baris
   `HUB_TOKEN=` diikuti token khusus shell.

3. Jalan shell.

   ```sh
   ./jalankan.sh
   ```

4. Cek empat hal, catat apa adanya:
   - Panel Noir menampilkan status agent asli dari hub, bukan label contoh.
   - Control Center: Wi-Fi, Bluetooth, brightness, volume terbaca asli
     atau berlabel contoh bila perintahnya tidak ada.
   - Profil Hemat mematikan blur dan animasi, wallpaper meredup.
   - Keluar lewat tombol Keluar atau Ctrl+Q, Fedora kembali seperti semula.

5. Ukur saat shell terbuka dan diam, di terminal lain.

   ```sh
   ./ukur.sh
   ```

   Pembanding Tahap A di N100: PSS idle 280,2 MB, CPU idle 0,10 persen,
   launcher 40 ms. Target: RAM di bawah 350 MB, CPU di bawah 2 persen,
   launcher di bawah 150 ms.

6. Kirim hasil ukur dan empat cek di atas ke Noir atau Rakit. Keputusan
   sesudah angka masuk: kunci Chrome app mode atau ukur Tauri, pasang
   autostart atau tahan, push atau tahan.
