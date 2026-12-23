#!/usr/bin/env python3
"""Tes NoirOS Tahap B di mesin Rakit (bukan N100, bukan hub produksi).

Autostart pasang/cabut di direktori sementara, sambungan hub lawan
mock lokal, profil daya dan kontrol lawan perintah palsu di PATH,
lalu shell utuh di Chromium headless dengan mock yang sama.
Tidak menyentuh hub produksi, autostart pengguna, atau sistem asli.
"""
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHOT = ROOT / "screenshots"
sys.path.insert(0, str(ROOT))

gagal = []


def cek(nama, kondisi, rincian=""):
    print(f"{'LOLOS' if kondisi else 'GAGAL'}  {nama}"
          + (f"  ({rincian})" if rincian else ""))
    if not kondisi:
        gagal.append(nama)


# --- A. Autostart pasang/cabut di direktori sementara ---
def tes_autostart(tmp):
    env = {**os.environ, "NOIROS_AUTOSTART_DIR": str(tmp / "autostart")}
    jalan = lambda skrip: subprocess.run(  # noqa: E731
        ["sh", str(ROOT / skrip)], env=env, capture_output=True, text=True)
    hasil = jalan("pasang-autostart.sh")
    berkas = tmp / "autostart" / "noiros.desktop"
    cek("Autostart terpasang di direktori sementara",
        hasil.returncode == 0 and berkas.is_file(), hasil.stdout.strip())
    isi = berkas.read_text()
    cek("File autostart menunjuk buka-shell.sh dan berpenanda",
        "buka-shell.sh" in isi and "X-NoirOS-Autostart=" in isi)
    cek("Pasang ulang idempoten", jalan("pasang-autostart.sh").returncode == 0)
    cek("Cabut autostart bersih",
        jalan("cabut-autostart.sh").returncode == 0 and not berkas.exists())
    cek("Cabut saat tidak terpasang tetap bersih",
        jalan("cabut-autostart.sh").returncode == 0)
    berkas.parent.mkdir(parents=True, exist_ok=True)
    berkas.write_text("[Desktop Entry]\nName=Punya Orang Lain\n")
    cek("File autostart asing tidak ditimpa",
        jalan("pasang-autostart.sh").returncode != 0
        and "Punya Orang Lain" in berkas.read_text())
    cek("File autostart asing tidak dihapus",
        jalan("cabut-autostart.sh").returncode != 0 and berkas.exists())


# --- B. Hub lawan mock lokal ---
MOCK = {"headers": None}


class MockHub(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        MOCK["headers"] = dict(self.headers)
        MOCK["path"] = self.path
        isi = json.dumps({
            "messages": [
                {"id": 1, "author": "Rakit", "body": "satu"},
                {"id": 2, "author": "Rakit", "body": "dua"},
                {"id": 3, "author": "Noir", "body": "tiga"},
            ],
            "decisions": [
                {"id": 9, "status": "open", "title": "Keputusan mock Tahap B"},
                {"id": 8, "status": "resolved", "title": "Sudah selesai"},
            ],
        }).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(isi)))
        self.end_headers()
        self.wfile.write(isi)


def buat_mock_hub():
    server = ThreadingHTTPServer(("127.0.0.1", 0), MockHub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


def tes_hub(tmp, url_mock):
    from hub_client import HubClient, baca_config
    config = tmp / "hub.env"
    config.write_text(f"HUB_URL={url_mock}\nHUB_TOKEN=token-mock-rahasia\n")
    config.chmod(0o600)
    status = HubClient(baca_config(config)).status()
    cek("Hub mock tersambung", status["tersambung"] is True)
    cek("Bearer token dan User-Agent terkirim ke mock",
        MOCK["headers"].get("Authorization") == "Bearer token-mock-rahasia"
        and MOCK["headers"].get("User-Agent") == "ruang-noir-watcher/1.0")
    cek("Poll mode peek, cursor tidak digeser",
        "mode=peek" in MOCK["path"], MOCK["path"])
    rakit = next(a for a in status["agent"] if a["nama"] == "Rakit")
    cek("Keadaan agent dari aktivitas hub mock",
        "2 pesan terbaca" in rakit["keadaan"], rakit["keadaan"])
    cek("Keputusan terbuka saja yang tampil",
        [d["judul"] for d in status["keputusan_menunggu"]]
        == ["Keputusan mock Tahap B"])
    cek("Token tidak bocor ke status frontend",
        "token-mock-rahasia" not in json.dumps(status))
    cek("Izin config 600 terbaca aman", status["izin_config_aman"] is True)
    config.chmod(0o644)
    cek("Izin config longgar terdeteksi",
        HubClient(baca_config(config)).status(paksa=True)["izin_config_aman"] is False)
    config.chmod(0o600)
    kosong = HubClient(baca_config(tmp / "tidak-ada.env")).status()
    cek("Tanpa token, status contoh jujur",
        kosong["tersambung"] is False and kosong["contoh"] is True)
    return config


# --- C. Daya dan kontrol lawan perintah palsu ---
def buat_bin_palsu(tmp):
    bin_dir = tmp / "bin"
    bin_dir.mkdir()
    state = tmp / "pp-state"
    state.write_text("balanced")
    log = tmp / "perintah.log"
    skrip = {
        "powerprofilesctl": f"""#!/bin/sh
echo "powerprofilesctl $@" >> "{log}"
if [ "$1" = get ]; then cat "{state}"; fi
if [ "$1" = set ]; then printf %s "$2" > "{state}"; fi
""",
    }
    for nama in ("nmcli", "bluetoothctl", "brightnessctl", "wpctl"):
        skrip[nama] = f'#!/bin/sh\necho "{nama} $@" >> "{log}"\n'
    for nama, isi in skrip.items():
        berkas = bin_dir / nama
        berkas.write_text(isi)
        berkas.chmod(0o755)
    return bin_dir, state, log


def tes_daya(bin_dir, state, log):
    os.environ["PATH"] = f"{bin_dir}:{os.environ['PATH']}"
    import daya
    cek("Profil sistem terbaca dari powerprofilesctl palsu",
        daya.profil_sistem() == "seimbang")
    hasil = daya.terapkan_profil("hemat")
    cek("Hemat memetakan ke power-saver sistem",
        hasil["ok"] and state.read_text() == "power-saver", str(hasil))
    cek("Profil tidak dikenal ditolak",
        daya.terapkan_profil("turbo")["ok"] is False)
    cek("Kontrol Wi-Fi dan Bluetooth jalan lewat whitelist",
        daya.kontrol("wifi", False)["ok"]
        and daya.kontrol("bluetooth", True)["ok"])
    daya.kontrol("brightness", 999)
    daya.kontrol("volume", -5)
    catatan = log.read_text()
    cek("Brightness dan volume dijepit ke rentang aman",
        "brightnessctl set 100%" in catatan
        and "set-volume @DEFAULT_AUDIO_SINK@ 0%" in catatan, catatan.strip())
    cek("Aksi di luar whitelist ditolak",
        daya.kontrol("rm-rf", True)["ok"] is False)


# --- D. Shell utuh dengan mock hub dan perintah palsu ---
def tes_shell(tmp, config, bin_dir, state):
    from playwright.sync_api import sync_playwright
    env = {**os.environ,
           "PATH": f"{bin_dir}:{os.environ['PATH']}",
           "NOIROS_HUB_ENV": str(config),
           "NOIROS_CACHE": str(tmp / "cache")}
    server = subprocess.Popen(
        [sys.executable, str(ROOT / "server.py")], env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    url = None
    for baris in server.stdout:
        if "jalan di" in baris:
            url = baris.strip().split()[-1]
            break
    assert url, "server tidak memberi URL"

    def ambil(path):
        with urllib.request.urlopen(url.rstrip("/") + path, timeout=5) as r:
            return json.loads(r.read())

    status = ambil("/status")
    cek("Status melaporkan kemampuan kontrol dan hub terkonfigurasi",
        status["kemampuan"]["profil_daya"] is True
        and status["hub_terkonfigurasi"] is True)
    hub = ambil("/hub")
    cek("Endpoint hub tersambung tanpa token",
        hub["tersambung"] is True
        and "token-mock-rahasia" not in json.dumps(hub))

    html = urllib.request.urlopen(url, timeout=5).read().decode()
    token_shell = re.search(r'const TOKEN = "([0-9a-f]+)"', html).group(1)
    req = urllib.request.Request(
        url + "profil", method="POST",
        data=json.dumps({"profil": "performa"}).encode(),
        headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=5)
        cek("Endpoint profil menolak tanpa token shell", False)
    except urllib.error.HTTPError as e:
        cek("Endpoint profil menolak tanpa token shell", e.code == 403)

    SHOT.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1600, "height": 900})
        galat = []
        page.on("console", lambda m: galat.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: galat.append(str(e)))
        page.goto(url)
        page.wait_for_timeout(1200)
        cek("Top bar Noir tersambung dari hub mock",
            "Noir tersambung" in page.locator("#status-noir").inner_text())
        cek("Label data contoh berganti hub tersambung",
            page.locator("#label-data-jendela").inner_text().lower() == "hub tersambung")
        cek("Keputusan mock tampil di Desktop",
            "Keputusan mock Tahap B" in page.locator("#daftar-keputusan").inner_text())
        cek("Kartu Rakit memakai keadaan hub asli",
            "2 pesan terbaca" in page.locator('[data-agent="Rakit"]').inner_text())
        page.screenshot(path=SHOT / "07-desktop-hub-mock-1600x900.png")

        page.click('.dock-item[data-permukaan="control"]')
        page.wait_for_timeout(400)
        cek("Control Center menyatakan kontrol tersambung",
            "tersambung ke sistem" in page.locator("#cc-bluetooth-rincian").inner_text().lower())
        page.screenshot(path=SHOT / "08-control-center-tahap-b-1600x900.png")
        page.click('[data-profil="hemat"]')
        page.wait_for_timeout(600)
        toast = page.locator("#toast").inner_text()
        cek("Profil Hemat diterapkan ke sistem palsu",
            state.read_text() == "power-saver" and "power-saver" in toast, toast)
        cek("Hemat tetap mematikan blur",
            page.evaluate("getComputedStyle(document.querySelector('#dock')).backdropFilter") == "none")
        saklar = page.locator('[data-saklar="Bluetooth"]')
        saklar.click()
        page.wait_for_timeout(500)
        cek("Saklar Bluetooth mengubah sistem palsu",
            "di sistem lewat bluetoothctl" in page.locator("#toast").inner_text(),
            page.locator("#toast").inner_text())
        page.keyboard.press("Escape")
        page.click('.dock-item[data-permukaan="hemat"]')
        page.wait_for_timeout(400)
        page.screenshot(path=SHOT / "09-hemat-tahap-b-1600x900.png")
        cek("Tanpa galat konsol Tahap B", not galat, "; ".join(galat[:3]))
        browser.close()
    server.terminate()
    server.wait(timeout=5)


def main():
    tmp = Path(tempfile.mkdtemp(prefix="noiros-tahap-b-"))
    tes_autostart(tmp)
    mock, url_mock = buat_mock_hub()
    config = tes_hub(tmp, url_mock)
    bin_dir, state, log = buat_bin_palsu(tmp)
    tes_daya(bin_dir, state, log)
    tes_shell(tmp, config, bin_dir, state)
    mock.shutdown()
    if gagal:
        print(f"\n{len(gagal)} tes GAGAL: {gagal}")
        sys.exit(1)
    print("\nSemua tes Tahap B lolos.")


if __name__ == "__main__":
    main()
