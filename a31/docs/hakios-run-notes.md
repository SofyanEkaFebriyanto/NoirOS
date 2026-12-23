
## 2026-12-09 malam run 1-3
- Run1 (xnu-first.img, watcher OFF): stuck layar gelap garis merah, force restart VolUp+Power, log hilang (marker DRAM).
- Run2 (watcher 45, marker pmsg tail, font): stuck "Jumping to XNU", force restart, log hilang lagi.
- Run3 (checkpoint=5, verbose, marker 3 lokasi ramoops): kernel sampai checkpoint 5, balik sendiri "reason 2 (checkpoint) code 0x5", loader fault vector 0x0 ESR 0x11... ELR 0x40001... FAR 0x0 pas chain balik, "starting Android" lama tapi akhirnya booting Android sendiri. Log run3 BELUM dibaca (Sofyan tidur, lanjut besok).
- Boot partition sekarang berisi loader run3: default chain Android, flag pmsg sudah terkonsumsi. Aman daily; opsi flash boot-backup bila Sofyan mau.
- Loader build pakai zig cc shim (build/shim/clang), clang apt hilang pasca VM replace.
