#!/usr/bin/env python3
"""Tes R1 real-time NoirOS di mesin Rakit (mock lokal, bukan N100).

Unit sesi dan mailbox sinyal, endpoint server dengan token penerima,
lalu pipa chunk utuh di Chromium headless: shell mengirim stream
layar dan suara mock (canvas captureStream plus osilator, pengganti
portal Wayland dan mikrofon asli), penerima Noir menjawab, frame dan
audio pertama terkonfirmasi, latensi respons pertama dan waktu kirim chunk diukur, tombol berhenti di top bar benar-benar mematikan
track dan sesi, catatan sesi lokal terbaca. Tidak menyambung layanan
produksi, token mock hanya di direktori sementara.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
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


def tes_unit(tmp):
    from realtime import Realtime, baca_config
    config = tmp / "realtime.env"
    config.write_text("REALTIME_TOKEN=token-mock-r1\n")
    config.chmod(0o600)
    rt = Realtime(baca_config(config), state_dir=tmp / "state")
    cek("Config penerima terbaca, izin 600 aman",
        rt.penerima_terkonfigurasi and rt.status()["izin_config_aman"])
    cek("Token penerima cocok dan yang salah ditolak",
        rt.token_penerima_ok("token-mock-r1")
        and not rt.token_penerima_ok("salah"))
    cek("Tanpa config penerima, mulai ditolak jujur",
        Realtime(None, state_dir=tmp / "state2").mulai()["ok"] is False)
    cek("Mulai sesi state menunggu",
        rt.mulai()["ok"] and rt.status()["state"] == "menunggu")
    cek("Mulai dobel ditolak", rt.mulai()["ok"] is False)
    cek("Sinyal ack masuk kotak pengirim",
        rt.kirim_sinyal("penerima", {"tipe": "ack",
                                     "jenis": "frame-pertama"})["ok"]
        and rt.ambil_sinyal("pengirim")["pesan"][0]["tipe"] == "ack")
    cek("Chunk media diterima dan diambil penerima",
        rt.terima_chunk(0, 1000, b"segmen-awal")["ok"]
        and rt.ambil_chunk(-1, tunggu=0)[1] == b"segmen-awal")
    cek("Chunk berikutnya sesudah seq terakhir",
        rt.terima_chunk(1, 1250, b"chunk-dua")["ok"]
        and rt.ambil_chunk(0, tunggu=0)[0]["seq"] == 1)
    cek("Tipe sinyal liar ditolak",
        rt.kirim_sinyal("pengirim", {"tipe": "klik"})["ok"] is False)
    hasil = rt.telemetri({"audio_pertama": True})
    cek("Audio pertama jadi indikator mendengar",
        hasil["state"] == "mendengar"
        and hasil["respons_pertama_ms"] is not None)
    hasil = rt.telemetri({"frame_pertama": True, "rtt_ms": 12, "fps": 15})
    cek("Frame pertama jadi indikator melihat",
        hasil["state"] == "melihat" and hasil["rtt_ms"] == 12)
    rt.narasi("Noir melihat layar shell sekarang.")
    cek("Berhenti mengisi pesan berhenti buat lawan",
        rt.berhenti()["state"] == "berhenti"
        and rt.ambil_sinyal("penerima")["pesan"][0]["tipe"] == "berhenti")
    log = (tmp / "state" / "realtime-sesi.jsonl").read_text()
    aksi = [json.loads(b)["aksi"] for b in log.splitlines()]
    cek("Catatan sesi memuat tiap aksi",
        all(a in aksi for a in
            ("mulai", "sinyal", "telemetri", "narasi", "berhenti")),
        ",".join(aksi))
    cek("Token tidak masuk catatan sesi", "token-mock-r1" not in log)
    config.chmod(0o644)
    cek("Izin config longgar terdeteksi",
        baca_config(config)["izin_aman"] is False)
    config.chmod(0o600)


MOCK_CAPTURE = """
() => {
  const canvas = document.createElement('canvas');
  canvas.width = 640; canvas.height = 360;
  const ctx = canvas.getContext('2d');
  let n = 0;
  setInterval(() => {
    ctx.fillStyle = '#101218'; ctx.fillRect(0, 0, 640, 360);
    ctx.fillStyle = '#8b6cf0';
    ctx.beginPath(); ctx.arc(80 + (n++ * 7) % 480, 180, 42, 0, 7); ctx.fill();
    ctx.fillStyle = '#f4f5f7'; ctx.font = '28px system-ui';
    ctx.fillText('Mock layar R1 ' + n, 36, 52);
  }, 66);
  const layar = canvas.captureStream(15);
  const audioCtx = new AudioContext();
  const osilator = audioCtx.createOscillator();
  osilator.frequency.value = 440;
  const tujuan = audioCtx.createMediaStreamDestination();
  const gain = audioCtx.createGain(); gain.gain.value = 0.12;
  osilator.connect(gain); gain.connect(tujuan); osilator.start();
  navigator.mediaDevices.getDisplayMedia = async () =>
    new MediaStream([...layar.getVideoTracks(),
                     ...tujuan.stream.getAudioTracks()]);
  navigator.mediaDevices.getUserMedia = async () =>
    new MediaStream(tujuan.stream.getAudioTracks());
  window.__rtMock = {layar, tujuan};
}
"""


def tes_e2e(tmp):
    from playwright.sync_api import sync_playwright
    config = tmp / "realtime.env"
    env = {**os.environ,
           "NOIROS_REALTIME_ENV": str(config),
           "NOIROS_HUB_ENV": str(tmp / "tidak-ada-hub.env"),
           "NOIROS_CACHE": str(tmp / "cache"),
           "NOIROS_STATE": str(tmp / "state-e2e")}
    server = subprocess.Popen(
        [sys.executable, str(ROOT / "server.py")], env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        baris = server.stdout.readline()
        url = baris.strip().rsplit(" ", 1)[-1]
        cek("Server lokal jalan", url.startswith("http://127.0.0.1:"), url)

        def ambil(jalur, header=None):
            req = urllib.request.Request(url.rstrip("/") + jalur,
                                         headers=header or {})
            try:
                with urllib.request.urlopen(req, timeout=5) as r:
                    return r.status, r.read().decode()
            except urllib.error.HTTPError as e:
                return e.code, e.read().decode()

        kode, _ = ambil("/realtime/sinyal?untuk=penerima")
        cek("Endpoint penerima tanpa token ditolak 403", kode == 403)
        kode, isi = ambil("/realtime/status")
        cek("Status realtime tanpa token di isi",
            kode == 200 and "token-mock-r1" not in isi, isi[:120])

        with sync_playwright() as pw:
            browser = pw.chromium.launch(args=[
                "--autoplay-policy=no-user-gesture-required"])
            konteks = browser.new_context(viewport={"width": 1600,
                                                    "height": 900})
            galat = []
            shell = konteks.new_page()
            shell.on("pageerror", lambda e: galat.append(str(e)))
            shell.goto(url)
            shell.evaluate(MOCK_CAPTURE)
            penerima = konteks.new_page()
            penerima.on("pageerror", lambda e: galat.append(str(e)))
            penerima.goto(url.rstrip("/") + "/penerima#token=token-mock-r1")
            penerima.click("#btn-sambung")
            shell.keyboard.press("Alt+n")
            shell.wait_for_selector("#btn-rt-mulai")
            cek("Indikator awal berhenti dan stream mati",
                "Berhenti" in shell.inner_text("#pil-realtime"))
            t0 = time.time()
            shell.click("#btn-rt-mulai")
            shell.wait_for_function(
                "document.querySelector('#pil-realtime')"
                ".textContent.includes('melihat')", timeout=15000)
            dinding_ms = round((time.time() - t0) * 1000)
            cek("Indikator shell Noir melihat dari ack penerima", True,
                f"{dinding_ms} ms dinding termasuk klik tes")
            cek("Indikator top bar tampil saat stream jalan",
                shell.is_visible("#status-realtime"))
            penerima.wait_for_function(
                "document.querySelector('#pil-state')"
                ".textContent.includes('melihat')", timeout=5000)
            cek("Penerima Noir melihat frame mock", True)
            shell.wait_for_function(
                "document.querySelector('#realtime-latensi')"
                ".textContent.includes('kirim chunk')", timeout=8000)
            latensi = shell.inner_text("#realtime-latensi")
            kode, isi = ambil("/realtime/status")
            status = json.loads(isi)
            cek("Latensi respons pertama terukur di bawah 1 detik lokal",
                status["respons_pertama_ms"] is not None
                and status["respons_pertama_ms"] < 1000,
                f"respons_pertama={status['respons_pertama_ms']} ms "
                f"rtt={status['rtt_ms']} ms; {latensi}")
            print(f"ANGKA LOKAL mock mesin Rakit, bukan N100: "
                  f"respons pertama {status['respons_pertama_ms']} ms, "
                  f"kirim chunk {status['rtt_ms']} ms, "
                  f"chunk {status['chunk']}, byte {status['byte']}")
            shell.screenshot(
                path=str(SHOT / "10-realtime-melihat-1600x900.png"))
            penerima.screenshot(
                path=str(SHOT / "11-penerima-noir-1600x900.png"))
            narasi = penerima.inner_text("#narasi")
            cek("Narasi live penerima dari peristiwa asli",
                "melihat" in narasi, narasi.replace("\n", " ")[:140])

            shell.click("#status-realtime")
            shell.wait_for_function(
                "document.querySelector('#pil-realtime')"
                ".textContent.includes('Berhenti')", timeout=5000)
            cek("Tombol berhenti top bar menghentikan stream", True)
            cek("Indikator top bar sembunyi sesudah berhenti",
                not shell.is_visible("#status-realtime"))
            track_mati = shell.evaluate(
                "() => window.__rtMock.layar.getTracks()"
                ".every(t => t.readyState === 'ended')")
            cek("Track tangkapan benar-benar mati", track_mati)
            penerima.wait_for_function(
                "document.querySelector('#pil-state')"
                ".textContent.includes('Berhenti')", timeout=8000)
            cek("Penerima tahu stream berhenti", True)
            cek("Nol galat halaman", not galat, "; ".join(galat))
            browser.close()

        log = (tmp / "state-e2e" / "realtime-sesi.jsonl").read_text()
        aksi = [json.loads(b)["aksi"] for b in log.splitlines()]
        cek("Catatan sesi e2e lengkap",
            all(a in aksi for a in
                ("mulai", "sinyal", "telemetri", "narasi", "berhenti")),
            ",".join(aksi))
        cek("Token tidak masuk catatan sesi e2e",
            "token-mock-r1" not in log)
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()


def main():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        tes_unit(tmp)
        tes_e2e(tmp)
    print()
    if gagal:
        print(f"{len(gagal)} cek GAGAL: {', '.join(gagal)}")
        return 1
    print("Semua cek R1 real-time lolos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
