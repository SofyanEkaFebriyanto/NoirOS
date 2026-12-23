#!/usr/bin/env python3
"""NoirOS shell Tahap B: server lokal kecil.

Tugasnya: menyajikan shell, membuka aplikasi Fedora asli dari dock dan
launcher lewat whitelist perintah, melaporkan status perangkat yang
benar-benar terbaca (baterai, Wi-Fi), membaca status agent dari hub
Ruang Noir bila token lokal pengguna diatur (hub_client.py, token
tidak pernah sampai ke frontend), dan menerapkan profil daya serta
kontrol sistem tanpa sudo (daya.py). Semua yang tidak terbaca
dilaporkan jujur, shell yang memberi label contoh.

Jalan sebagai pengguna biasa, bind 127.0.0.1 saja, tanpa sudo.
Endpoint aksi wajib header X-Noir-Token yang hanya diketahui shell.
"""
import argparse
import json
import os
import secrets
import shutil
import signal
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SHELL = ROOT / "shell" / "index.html"
CACHE = Path(os.environ.get("NOIROS_CACHE",
                            Path.home() / ".cache" / "noiros-prototype"))
TOKEN = secrets.token_hex(16)

sys.path.insert(0, str(ROOT))
import daya  # noqa: E402
from hub_client import HubClient  # noqa: E402
from realtime import Realtime  # noqa: E402

HUB = HubClient()
REALTIME = Realtime()
PENERIMA = ROOT / "penerima" / "index.html"

# Whitelist aplikasi asli. Nilai: daftar kandidat perintah, yang pertama
# ditemukan di PATH yang dipakai. Tanpa shell=True, argumen tetap.
APLIKASI = {
    "terminal": [["ptyxis"], ["gnome-terminal"], ["konsole"], ["xfce4-terminal"], ["xterm"]],
    "file": [["nautilus", str(Path.home())], ["dolphin", str(Path.home())],
             ["xdg-open", str(Path.home())]],
    "browser": [["firefox"], ["chromium"], ["chromium-browser"], ["google-chrome"]],
    "kode": [["code"], ["codium"]],
    "pengaturan": [["gnome-control-center"], ["systemsettings"]],
}


def baca_baterai():
    basis = Path("/sys/class/power_supply")
    if not basis.is_dir():
        return None
    for entri in sorted(basis.iterdir()):
        tipe = entri / "type"
        kapasitas = entri / "capacity"
        if tipe.is_file() and tipe.read_text().strip() == "Battery" and kapasitas.is_file():
            status = entri / "status"
            return {
                "persen": int(kapasitas.read_text().strip()),
                "status": status.read_text().strip() if status.is_file() else "tidak diketahui",
            }
    return None


def baca_wifi():
    nmcli = shutil.which("nmcli")
    if not nmcli:
        return None
    try:
        hasil = subprocess.run(
            [nmcli, "-t", "-f", "ACTIVE,SSID,SIGNAL", "dev", "wifi"],
            capture_output=True, text=True, timeout=3,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    for baris in hasil.stdout.splitlines():
        bagian = baris.split(":")
        if len(bagian) >= 3 and bagian[0] == "yes":
            return {"ssid": bagian[1], "sinyal": int(bagian[2]) if bagian[2].isdigit() else None}
    return {"ssid": None, "sinyal": None}


class Penangan(BaseHTTPRequestHandler):
    server_version = "NoirOSShell/0.3"

    def log_message(self, *args):  # diam, shell bukan layanan publik
        pass

    def kirim_json(self, kode, data):
        isi = json.dumps(data).encode()
        self.send_response(kode)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(isi)))
        self.end_headers()
        self.wfile.write(isi)

    def token_ok(self):
        return secrets.compare_digest(self.headers.get("X-Noir-Token", ""), TOKEN)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            html = SHELL.read_text(encoding="utf-8").replace("__NOIR_TOKEN__", TOKEN)
            isi = html.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(isi)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(isi)
        elif self.path == "/status":
            self.kirim_json(200, {
                "baterai": baca_baterai(),
                "wifi": baca_wifi(),
                "aplikasi": {k: any(shutil.which(c[0]) for c in v) for k, v in APLIKASI.items()},
                "kemampuan": daya.kemampuan(),
                "profil_sistem": daya.profil_sistem(),
                "hub_terkonfigurasi": HUB.terkonfigurasi,
            })
        elif self.path == "/hub":
            self.kirim_json(200, HUB.status())
        elif self.path == "/penerima":
            # Halaman penerima Noir. Token penerima tidak ada di
            # halaman ini, penerima membawanya sendiri.
            isi = PENERIMA.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(isi)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(isi)
        elif self.path.startswith("/realtime/sinyal"):
            if not REALTIME.token_penerima_ok(
                    self.headers.get("X-Realtime-Token", "")):
                self.kirim_json(403, {"ok": False,
                                      "alasan": "token penerima tidak cocok"})
            else:
                self.kirim_json(200, REALTIME.ambil_sinyal("penerima", tunggu=15))
        elif self.path == "/realtime/status":
            self.kirim_json(200, REALTIME.status())
        elif self.path.startswith("/realtime/chunk"):
            if not REALTIME.token_penerima_ok(
                    self.headers.get("X-Realtime-Token", "")):
                self.kirim_json(403, {"ok": False,
                                      "alasan": "token penerima tidak cocok"})
                return
            sejak = -1
            if "sejak=" in self.path:
                try:
                    sejak = int(self.path.split("sejak=", 1)[1].split("&")[0])
                except ValueError:
                    sejak = -1
            meta, data = REALTIME.ambil_chunk(sejak, tunggu=15)
            self.send_response(200)
            self.send_header("Content-Type",
                             meta.get("mime") or "application/octet-stream")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Rt-State", meta.get("state", "berhenti"))
            if "seq" in meta:
                self.send_header("X-Rt-Seq", str(meta["seq"]))
                self.send_header("X-Rt-T0", str(meta["t0"]))
            self.end_headers()
            if data:
                self.wfile.write(data)
        else:
            self.kirim_json(404, {"ok": False, "alasan": "tidak ditemukan"})

    def do_POST(self):
        # Endpoint penerima Noir memakai token realtime.env, bukan
        # token shell. Token tidak pernah sampai ke halaman shell.
        if self.path in ("/realtime/narasi",) or (
                self.path == "/realtime/sinyal"
                and self.headers.get("X-Realtime-Token")):
            if not REALTIME.token_penerima_ok(
                    self.headers.get("X-Realtime-Token", "")):
                self.kirim_json(403, {"ok": False,
                                      "alasan": "token penerima tidak cocok"})
                return
            panjang = int(self.headers.get("Content-Length", 0))
            try:
                data = json.loads(self.rfile.read(panjang) or b"{}")
            except json.JSONDecodeError:
                data = {}
            if self.path == "/realtime/narasi":
                self.kirim_json(200, REALTIME.narasi(data.get("teks", "")))
            else:
                self.kirim_json(200, REALTIME.kirim_sinyal("penerima", data))
            return
        if self.path == "/realtime/telemetri" and \
                self.headers.get("X-Realtime-Token"):
            if not REALTIME.token_penerima_ok(
                    self.headers.get("X-Realtime-Token", "")):
                self.kirim_json(403, {"ok": False,
                                      "alasan": "token penerima tidak cocok"})
                return
            panjang = int(self.headers.get("Content-Length", 0))
            try:
                data = json.loads(self.rfile.read(panjang) or b"{}")
            except json.JSONDecodeError:
                data = {}
            self.kirim_json(200, REALTIME.telemetri(data))
            return
        if not self.token_ok():
            self.kirim_json(403, {"ok": False, "alasan": "token tidak cocok"})
            return
        if self.path == "/realtime/chunk":
            panjang = int(self.headers.get("Content-Length", 0))
            data_chunk = self.rfile.read(panjang)
            try:
                seq = int(self.headers.get("X-Rt-Seq", "-1"))
                t0 = int(self.headers.get("X-Rt-T0", "0"))
            except ValueError:
                seq, t0 = -1, 0
            self.kirim_json(200, REALTIME.terima_chunk(seq, t0, data_chunk))
            return
        panjang = int(self.headers.get("Content-Length", 0))
        try:
            data = json.loads(self.rfile.read(panjang) or b"{}")
        except json.JSONDecodeError:
            data = {}
        if self.path == "/buka":
            self.buka_aplikasi(data.get("app", ""))
        elif self.path == "/profil":
            self.kirim_json(200, daya.terapkan_profil(data.get("profil", "")))
        elif self.path == "/kontrol":
            self.kirim_json(200, daya.kontrol(data.get("aksi", ""),
                                              data.get("nilai")))
        elif self.path == "/ukur":
            CACHE.mkdir(parents=True, exist_ok=True)
            with open(CACHE / "ukur.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps({"waktu": time.time(), **data}) + "\n")
            self.kirim_json(200, {"ok": True})
        elif self.path == "/hub/pesan":
            self.kirim_json(200, HUB.kirim_pesan(
                data.get("ruangan", "tim"), data.get("teks", ""),
                konfirmasi=bool(data.get("konfirmasi"))))
        elif self.path == "/hub/tugas":
            self.kirim_json(200, HUB.buat_tugas(
                data.get("judul", ""), data.get("untuk", "Noir"),
                data.get("detail", ""), data.get("wilayah", "shell")))
        elif self.path == "/hub/tugas/ubah":
            self.kirim_json(200, HUB.ubah_tugas(
                data.get("id"), data.get("status", "")))
        elif self.path == "/hub/keputusan":
            self.kirim_json(200, HUB.putuskan(
                data.get("id"), data.get("pilihan", ""),
                konfirmasi=bool(data.get("konfirmasi"))))
        elif self.path == "/hub/notifikasi":
            self.kirim_json(200, HUB.notifikasi(data.get("sejak_id", 0)))
        elif self.path == "/realtime/mulai":
            self.kirim_json(200, REALTIME.mulai(
                layar=data.get("layar", True),
                mikrofon=data.get("mikrofon", True),
                mime=str(data.get("mime", "video/webm"))[:80]))
        elif self.path == "/realtime/berhenti":
            self.kirim_json(200, REALTIME.berhenti(oleh="pengirim"))
        elif self.path == "/realtime/sinyal":
            self.kirim_json(200, REALTIME.kirim_sinyal("pengirim", data))
        elif self.path == "/realtime/ambil":
            self.kirim_json(200, REALTIME.ambil_sinyal("pengirim", tunggu=15))
        elif self.path == "/realtime/telemetri":
            self.kirim_json(200, REALTIME.telemetri(data))
        elif self.path == "/keluar":
            self.kirim_json(200, {"ok": True})
            threading.Thread(target=self.server.matikan, daemon=True).start()
        else:
            self.kirim_json(404, {"ok": False, "alasan": "tidak ditemukan"})

    def buka_aplikasi(self, app):
        kandidat = APLIKASI.get(app)
        if kandidat is None:
            self.kirim_json(400, {"ok": False, "alasan": f"aplikasi {app} tidak ada di whitelist"})
            return
        for perintah in kandidat:
            if shutil.which(perintah[0]):
                try:
                    subprocess.Popen(perintah, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL, start_new_session=True)
                except OSError as e:
                    self.kirim_json(500, {"ok": False, "alasan": str(e)})
                    return
                self.kirim_json(200, {"ok": True, "perintah": perintah[0]})
                return
        nama = ", ".join(c[0] for c in kandidat)
        self.kirim_json(200, {"ok": False,
                              "alasan": f"belum tersambung, tidak ada perintah yang ditemukan ({nama})"})


class Server(ThreadingHTTPServer):
    daemon_threads = True
    browser = None

    def matikan(self):
        time.sleep(0.2)
        if self.browser and self.browser.poll() is None:
            self.browser.terminate()
        self.shutdown()


def perintah_browser(url):
    """Browser fullscreen tanpa bingkai, profil terpisah supaya sesi
    pengguna tidak tersentuh. Chromium pakai --app, Firefox pakai
    --kiosk dengan profil sendiri."""
    profil = CACHE / "profil-browser"
    profil.mkdir(parents=True, exist_ok=True)
    for nama in ("chromium", "chromium-browser", "google-chrome", "brave"):
        jalur = shutil.which(nama)
        if jalur:
            return [jalur, f"--app={url}", f"--user-data-dir={profil}",
                    "--no-first-run", "--disable-extensions"]
    firefox = shutil.which("firefox")
    if firefox:
        return [firefox, "--kiosk", "--profile", str(profil), url]
    return None


def main():
    parser = argparse.ArgumentParser(description="NoirOS shell Tahap B")
    parser.add_argument("--buka-browser", action="store_true",
                        help="buka shell fullscreen di browser dan mati saat browser ditutup")
    parser.add_argument("--port", type=int, default=0, help="port lokal, 0 berarti acak")
    args = parser.parse_args()

    server = Server(("127.0.0.1", args.port), Penangan)
    port = server.server_address[1]
    url = f"http://127.0.0.1:{port}/"
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / "run.json").write_text(json.dumps(
        {"pid": os.getpid(), "port": port, "url": url, "mulai": time.time()}))
    print(f"NoirOS prototype jalan di {url}", flush=True)

    if args.buka_browser:
        perintah = perintah_browser(url)
        if perintah is None:
            print("Browser tidak ditemukan (chromium/firefox). Buka URL di atas manual.",
                  file=sys.stderr)
        else:
            server.browser = subprocess.Popen(perintah)
            print(f"Browser: {perintah[0]} (pid {server.browser.pid})", flush=True)
            threading.Thread(target=lambda: (server.browser.wait(), server.shutdown()),
                             daemon=True).start()

    def berhenti(*_):
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGINT, berhenti)
    signal.signal(signal.SIGTERM, berhenti)
    try:
        server.serve_forever()
    finally:
        if server.browser and server.browser.poll() is None:
            server.browser.terminate()
        (CACHE / "run.json").unlink(missing_ok=True)
        print("NoirOS prototype ditutup bersih.", flush=True)


if __name__ == "__main__":
    main()
