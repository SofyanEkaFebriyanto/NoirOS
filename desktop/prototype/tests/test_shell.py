#!/usr/bin/env python3
"""Tes shell NoirOS Tahap A di mesin Rakit (bukan N100).

Menjalankan server.py tanpa browser, membuka shell di Chromium
headless 1600x900, menguji launcher, profil Hemat, quick capture,
dock, dan mengambil screenshot lima permukaan. Mengukur RSS pohon
proses Chromium halaman kosong lawan shell sebagai pembanding awal.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SHOT = ROOT / "screenshots"
sys.path.insert(0, str(ROOT))
from ukur import pohon, rss_kb  # noqa: E402

gagal = []


def cek(nama, kondisi, rincian=""):
    print(f"{'LOLOS' if kondisi else 'GAGAL'}  {nama}" + (f"  ({rincian})" if rincian else ""))
    if not kondisi:
        gagal.append(nama)


def rss_browser():
    """RSS total proses chromium headless shell yang sedang jalan."""
    total = 0
    for entri in Path("/proc").iterdir():
        if not entri.name.isdigit():
            continue
        try:
            cmd = (entri / "cmdline").read_bytes().decode(errors="ignore")
        except OSError:
            continue
        if "headless_shell" in cmd or "chromium" in cmd:
            total += rss_kb(int(entri.name))
    return total


def main():
    SHOT.mkdir(exist_ok=True)
    # Isolasi: tanpa token hub, data contoh yang diuji, bukan hub asli.
    env = {**os.environ,
           "NOIROS_HUB_ENV": str(Path(tempfile.mkdtemp()) / "tidak-ada.env"),
           "NOIROS_CACHE": tempfile.mkdtemp()}
    server = subprocess.Popen(
        [sys.executable, str(ROOT / "server.py")], env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    url = None
    for baris in server.stdout:
        if "jalan di" in baris:
            url = baris.strip().split()[-1]
            break
    assert url, "server tidak memberi URL"
    print(f"Server tes: {url} pid {server.pid}")
    rss_server = rss_kb(server.pid) / 1024
    print(f"RSS server.py: {rss_server:.1f} MB")

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1600, "height": 900})
        galat = []
        page.on("console", lambda m: galat.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: galat.append(str(e)))

        page.goto("about:blank")
        page.wait_for_timeout(800)
        rss_kosong = rss_browser() / 1024
        print(f"RSS Chromium halaman kosong: {rss_kosong:.1f} MB")

        page.goto(url)
        page.wait_for_timeout(900)
        rss_shell = rss_browser() / 1024
        print(f"RSS Chromium shell NoirOS: {rss_shell:.1f} MB "
              f"(selisih dari kosong {rss_shell - rss_kosong:+.1f} MB)")

        cek("Desktop tampil, enam agent",
            page.locator(".kartu-agent").count() == 6)
        cek("Label contoh pada data contoh",
            page.locator("#jendela .contoh").count() >= 3)
        cek("Jam top bar terisi", page.locator("#jam-tengah").inner_text() != "")
        page.screenshot(path=SHOT / "01-desktop-1600x900.png")

        # Launcher: buka, filter, panah, Enter, Esc
        page.keyboard.press("Meta+Space")
        page.wait_for_timeout(300)
        cek("Launcher terbuka Windows+Space", page.locator("#overlay-launcher.buka").count() == 1)
        ukur = page.locator("#launcher-ukur").inner_text()
        cek("Waktu buka launcher terukur", "ms" in ukur, ukur)
        page.screenshot(path=SHOT / "02-launcher-1600x900.png")
        page.fill("#launcher-input", "term")
        page.wait_for_timeout(200)
        judul = page.locator("[data-hasil] .judul").all_inner_texts()
        cek("Filter launcher menyaring", any("Terminal" in j for j in judul)
            and not any("Browser" in j for j in judul), str(judul))
        cek("Perintah Noir ungu di hasil teratas",
            page.locator("[data-hasil].noir").count() == 1)
        page.keyboard.press("ArrowDown")
        cek("Panah bawah memindah pilihan",
            page.locator("[data-hasil].pilih").get_attribute("data-hasil") == "1")
        page.keyboard.press("ArrowUp")
        cek("Panah atas kembali",
            page.locator("[data-hasil].pilih").get_attribute("data-hasil") == "0")
        page.fill("#launcher-input", "control")
        page.wait_for_timeout(200)
        page.keyboard.press("ArrowDown")  # lewati perintah Noir
        page.keyboard.press("Enter")
        page.wait_for_timeout(300)
        cek("Enter menjalankan hasil terpilih (Control Center)",
            page.locator("#overlay-control.buka").count() == 1)
        page.screenshot(path=SHOT / "03-control-center-1600x900.png")
        page.keyboard.press("Escape")
        cek("Esc menutup permukaan",
            page.locator(".overlay.buka").count() == 0)

        # Panel Noir dan quick capture lokal
        page.keyboard.press("Alt+n")
        page.wait_for_timeout(300)
        cek("Panel Noir terbuka Alt+N", page.locator("#overlay-noir.buka").count() == 1)
        page.fill("#capture-input", "Catatan tes prototype")
        page.click("#btn-capture")
        page.wait_for_timeout(200)
        cek("Quick capture tersimpan dan tampil",
            "Catatan tes prototype" in page.locator("#daftar-capture").inner_text())
        page.screenshot(path=SHOT / "04-panel-noir-1600x900.png")
        page.keyboard.press("Escape")

        # Hemat Baterai dan profil Hemat sungguhan
        page.click('.dock-item[data-permukaan="hemat"]')
        page.wait_for_timeout(300)
        cek("Permukaan Hemat terbuka", page.locator("#overlay-hemat.buka").count() == 1)
        page.screenshot(path=SHOT / "05-hemat-baterai-1600x900.png")
        blur_sebelum = page.evaluate(
            "getComputedStyle(document.querySelector('#dock')).backdropFilter")
        page.click("#btn-tetap-hemat")
        page.wait_for_timeout(300)
        gaya = page.evaluate("""() => {
          const dock = getComputedStyle(document.querySelector('#dock'));
          const panel = getComputedStyle(document.querySelector('#hemat-panel'));
          const wp = getComputedStyle(document.querySelector('#wallpaper'));
          return {blur: dock.backdropFilter, animasi: panel.animationName,
                  wallpaper: wp.opacity, kelas: document.body.className};
        }""")
        cek("Hemat mematikan blur", gaya["blur"] == "none",
            f"sebelum {blur_sebelum}, sesudah {gaya['blur']}")
        cek("Hemat menghentikan animasi", gaya["animasi"] == "none", gaya["animasi"])
        cek("Hemat meredupkan wallpaper", float(gaya["wallpaper"]) < 0.5, gaya["wallpaper"])
        page.screenshot(path=SHOT / "06-hemat-aktif-1600x900.png")
        page.click("#btn-paksa-performa")
        page.wait_for_timeout(300)
        blur_sesudah = page.evaluate(
            "getComputedStyle(document.querySelector('#dock')).backdropFilter")
        cek("Performa mengembalikan blur", blur_sesudah != "none", blur_sesudah)
        page.keyboard.press("Escape")

        # Dock aplikasi asli: di mesin ini perintah mungkin tidak ada,
        # yang wajib adalah keterangan jujur, bukan tombol mati.
        page.click('.dock-item[data-app="terminal"]')
        page.wait_for_timeout(600)
        toast = page.locator("#toast").inner_text()
        cek("Dock Terminal memberi keterangan jujur",
            "Terminal" in toast and ("dibuka" in toast or "belum tersambung" in toast), toast)

        # Kartu agent memberi keterangan, saklar contoh berfungsi
        page.click('[data-agent="Rakit"]')
        page.wait_for_timeout(200)
        cek("Kartu agent memberi keterangan belum tersambung",
            "belum tersambung" in page.locator("#toast").inner_text())
        page.click('.dock-item[data-permukaan="control"]')
        page.wait_for_timeout(300)
        saklar = page.locator('[data-saklar="Bluetooth"]')
        sebelum = saklar.get_attribute("aria-checked")
        saklar.click()
        page.wait_for_timeout(600)  # saklar menunggu jawaban kontrol sistem
        cek("Saklar contoh mengubah state",
            saklar.get_attribute("aria-checked") != sebelum)
        page.keyboard.press("Escape")

        cek("Tanpa galat konsol", not galat, "; ".join(galat[:3]))
        browser.close()

    server.terminate()
    server.wait(timeout=5)
    print(json.dumps({"rss_server_mb": round(rss_server, 1),
                      "rss_chromium_kosong_mb": round(rss_kosong, 1),
                      "rss_chromium_shell_mb": round(rss_shell, 1)}))
    if gagal:
        print(f"\n{len(gagal)} tes GAGAL: {gagal}")
        sys.exit(1)
    print("\nSemua tes lolos.")


if __name__ == "__main__":
    main()
