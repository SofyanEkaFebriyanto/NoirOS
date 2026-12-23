#!/usr/bin/env python3
"""R1 real-time NoirOS: pipa stream layar dan suara satu arah ke Noir.

Arsitektur, dipilih buat Fedora KDE Wayland di N100 dan bisa dites
lawan mock lokal di mesin mana pun:

- Pengirim adalah shell sendiri di Chrome app mode. Tangkapan layar
  lewat getDisplayMedia, yang di Wayland berarti portal
  xdg-desktop-portal ScreenCast plus PipeWire, jadi pemilih layar
  sistem yang jadi gerbang persetujuan. Mikrofon lewat getUserMedia.
  Tidak ada tangkapan diam-diam dan tidak ada aksi klik atau ketik,
  itu R2.
- Media jalan sebagai chunk MediaRecorder (WebM VP8 dan Opus,
  potongan 250 ms) yang di-POST shell ke server lokal lalu diambil
  penerima lewat long-poll dan diputar dengan MediaSource. WebRTC
  dinilai lalu ditunda: ICE dan UDP gampang macet di jaringan nyata
  dan penerima agent lebih mudah mengolah chunk buat narasi dan
  transkripsi daripada peer browser. Ack frame dan audio pertama
  dari penerima balik lewat mailbox sinyal, bukan perintah input.
- Mailbox sinyal di server lokal ini membawa ack dan berhenti dua
  arah. Penerima
  membuktikan dirinya dengan token dari file lokal pengguna di luar
  repo, ~/.config/noiros/realtime.env izin 600, kunci
  REALTIME_TOKEN. Token tidak masuk repo, paket, chat, atau halaman
  shell. Tanpa file itu endpoint penerima mati dan shell menyatakan
  penerima belum diatur, tidak berpura-pura tersambung.
- Saat stream mati tidak ada peer connection, tidak ada tangkapan,
  tidak ada polling. Modul ini hanya state kecil di memori plus
  catatan sesi JSONL lokal, jadi idle shell tidak membengkak.

Catatan sesi: tiap aksi (mulai, sinyal, frame pertama, audio
pertama, telemetri ringkas, berhenti, galat) ditulis satu baris JSON
ke direktori state lokal, bawaan ~/.local/state/noiros/ dan bisa
diganti env NOIROS_STATE (dipakai tes). Isi catatan tidak memuat
token dan tidak memuat isi layar atau suara.
"""
import json
import os
import secrets
import stat
import threading
import time
from pathlib import Path

# State indikator yang jujur buat shell. Melihat berarti frame video
# benar-benar sampai di penerima, mendengar berarti audio sampai
# tanpa video, menunggu berarti sesi belum mengalir.
MENUNGGU = "menunggu"
MELIHAT = "melihat"
MENDENGAR = "mendengar"
BERHENTI = "berhenti"


def jalur_config():
    dari_env = os.environ.get("NOIROS_REALTIME_ENV")
    if dari_env:
        return Path(dari_env).expanduser()
    return Path.home() / ".config" / "noiros" / "realtime.env"


def baca_config(jalur=None):
    """Kembalikan {token, izin_aman} atau None bila belum diatur."""
    jalur = jalur or jalur_config()
    if not jalur.is_file():
        return None
    nilai = {}
    for baris in jalur.read_text(encoding="utf-8").splitlines():
        baris = baris.strip()
        if not baris or baris.startswith("#") or "=" not in baris:
            continue
        kunci, isi = baris.split("=", 1)
        nilai[kunci.strip()] = isi.strip().strip('"').strip("'")
    token = nilai.get("REALTIME_TOKEN")
    if not token:
        return None
    izin = stat.S_IMODE(jalur.stat().st_mode)
    return {"token": token, "izin_aman": izin == 0o600}


def direktori_state():
    dari_env = os.environ.get("NOIROS_STATE")
    if dari_env:
        return Path(dari_env).expanduser()
    return Path.home() / ".local" / "state" / "noiros"


class Realtime:
    """Satu sesi stream pada satu waktu, mailbox sinyal dua arah."""

    def __init__(self, config=None, state_dir=None):
        self.config = config if config is not None else baca_config()
        self.state_dir = Path(state_dir) if state_dir else direktori_state()
        self._kunci = threading.Lock()
        self._ada_sinyal = threading.Condition(self._kunci)
        self._sesi = None  # dict sesi aktif atau terakhir
        self._kotak = {"penerima": [], "pengirim": []}
        self._chunk = []  # [{seq, t0, data}], seq 0 segmen awal MSE
        self._chunk_byte = 0

    @property
    def penerima_terkonfigurasi(self):
        return self.config is not None

    def token_penerima_ok(self, token):
        return bool(self.config) and secrets.compare_digest(
            token or "", self.config["token"])

    # --- catatan sesi lokal ---
    def catat(self, aksi, **rincian):
        entri = {"waktu": time.time(), "aksi": aksi, **rincian}
        if self._sesi:
            entri.setdefault("sesi", self._sesi["id"])
        try:
            self.state_dir.mkdir(parents=True, exist_ok=True)
            with open(self.state_dir / "realtime-sesi.jsonl", "a",
                      encoding="utf-8") as f:
                f.write(json.dumps(entri) + "\n")
        except OSError:
            pass  # catatan gagal tidak boleh menjatuhkan stream
        return entri

    # --- siklus sesi ---
    def mulai(self, layar=True, mikrofon=True, mime="video/webm"):
        with self._kunci:
            if self._sesi and self._sesi["state"] != BERHENTI:
                return {"ok": False,
                        "alasan": "sesi stream sudah berjalan, hentikan dulu"}
            if not self.penerima_terkonfigurasi:
                return {"ok": False, "alasan":
                        "penerima Noir belum diatur, isi REALTIME_TOKEN di "
                        "~/.config/noiros/realtime.env izin 600"}
            self._sesi = {
                "id": secrets.token_hex(6),
                "state": MENUNGGU,
                "layar": bool(layar),
                "mikrofon": bool(mikrofon),
                "mulai": time.time(),
                "respons_pertama_ms": None,
                "rtt_ms": None,
                "fps": None,
                "alasan": "menunggu penerima Noir menjawab",
                "mime": mime,
                "chunk": 0,
                "byte": 0,
            }
            self._kotak = {"penerima": [], "pengirim": []}
            self._chunk = []
            self._chunk_byte = 0
            sesi = dict(self._sesi)
            # Penerima yang sambung sebelum sesi mulai sedang
            # long-poll menunggu; bangunkan supaya ia ikut sesi ini.
            self._ada_sinyal.notify_all()
        self.catat("mulai", layar=sesi["layar"], mikrofon=sesi["mikrofon"])
        return {"ok": True, "sesi": sesi["id"], "state": MENUNGGU}

    def berhenti(self, oleh="pengirim"):
        with self._kunci:
            if not self._sesi or self._sesi["state"] == BERHENTI:
                return {"ok": True, "state": BERHENTI,
                        "alasan": "tidak ada sesi berjalan"}
            self._sesi["state"] = BERHENTI
            self._sesi["alasan"] = f"dihentikan oleh {oleh}"
            self._sesi["selesai"] = time.time()
            # Lawan harus tahu sesi berhenti, bukan menebak dari
            # sambungan yang putus. Kotak diisi pesan berhenti saja.
            self._kotak = {"penerima": [{"tipe": "berhenti"}],
                           "pengirim": [{"tipe": "berhenti"}]}
            self._ada_sinyal.notify_all()
            ringkas = self._ringkas()
        self.catat("berhenti", oleh=oleh,
                   respons_pertama_ms=ringkas["respons_pertama_ms"],
                   rtt_ms=ringkas["rtt_ms"])
        return {"ok": True, **ringkas}

    # --- mailbox sinyal ---
    def kirim_sinyal(self, dari, pesan):
        """dari: pengirim atau penerima. Pesan diteruskan apa adanya
        ke kotak lawan, hanya tipe yang dikenal yang diterima."""
        if not isinstance(pesan, dict) or pesan.get("tipe") not in (
                "ack", "berhenti"):
            return {"ok": False, "alasan": "tipe sinyal tidak dikenal"}
        tujuan = "penerima" if dari == "pengirim" else "pengirim"
        with self._kunci:
            if not self._sesi or self._sesi["state"] == BERHENTI:
                return {"ok": False, "alasan": "tidak ada sesi berjalan"}
            self._kotak[tujuan].append(pesan)
            self._ada_sinyal.notify_all()
        self.catat("sinyal", dari=dari, tipe=pesan["tipe"])
        if pesan["tipe"] == "berhenti":
            return self.berhenti(oleh=dari)
        return {"ok": True}

    def ambil_sinyal(self, untuk, tunggu=0):
        # Long-poll: tahan permintaan sampai ada sinyal atau batas
        # tunggu habis. Lebih hemat dari polling berkala dan tidak
        # bergantung timer tab yang bisa di-throttle browser.
        with self._ada_sinyal:
            if tunggu and not self._kotak.get(untuk):
                self._ada_sinyal.wait(timeout=tunggu)
            isi = self._kotak.get(untuk, [])
            self._kotak[untuk] = []
            return {"ok": True, "pesan": isi,
                    "state": self._sesi["state"] if self._sesi else BERHENTI}

    # --- pipa chunk media ---
    MAKS_BUFFER = 12 * 1024 * 1024

    def terima_chunk(self, seq, t0_ms, data):
        with self._ada_sinyal:
            if not self._sesi or self._sesi["state"] == BERHENTI:
                return {"ok": False, "alasan": "tidak ada sesi berjalan"}
            self._chunk.append({"seq": int(seq), "t0": t0_ms,
                                "data": bytes(data)})
            self._chunk_byte += len(data)
            self._sesi["chunk"] += 1
            self._sesi["byte"] += len(data)
            # Buang chunk tengah tertua bila buffer penuh, segmen awal
            # seq 0 dipertahankan karena MediaSource membutuhkannya.
            while self._chunk_byte > self.MAKS_BUFFER and len(self._chunk) > 2:
                buang = self._chunk.pop(1)
                self._chunk_byte -= len(buang["data"])
            jumlah = self._sesi["chunk"]
            self._ada_sinyal.notify_all()
        if jumlah == 1 or jumlah % 20 == 0:
            self.catat("chunk", jumlah=jumlah, byte=len(data))
        return {"ok": True, "chunk": jumlah}

    def ambil_chunk(self, sejak, tunggu=15):
        """Chunk berikutnya sesudah seq sejak, long-poll. Kembalikan
        (meta, data) atau (None, b"") bila berhenti atau timeout."""
        with self._ada_sinyal:
            batas = time.time() + tunggu
            while True:
                sesi_jalan = self._sesi and self._sesi["state"] != BERHENTI
                if sesi_jalan:
                    for c in self._chunk:
                        if c["seq"] > sejak:
                            return ({"seq": c["seq"], "t0": c["t0"],
                                     "mime": self._sesi["mime"],
                                     "state": self._sesi["state"]},
                                    c["data"])
                # Belum ada sesi atau sesi sudah berhenti: penerima
                # menunggu sesi berikutnya, bukan berhenti sendiri.
                # Long-poll sampai sesi baru mulai atau timeout,
                # jangan jawab seketika supaya penerima tidak
                # memutar permintaan tanpa jeda. Chunk sesi lama
                # tidak pernah dikirim ke penerima yang baru sambung.
                sisa = batas - time.time()
                if sisa <= 0:
                    return ({"state": MENUNGGU if not sesi_jalan
                             else self._sesi["state"]}, b"")
                self._ada_sinyal.wait(timeout=sisa)

    # --- telemetri dan indikator jujur ---
    def telemetri(self, data):
        """Data dari pengirim atau penerima: ack frame/audio pertama,
        rtt hasil ping kanal data, fps. State indikator diturunkan
        dari bukti sampai di penerima, bukan dari niat pengirim."""
        with self._kunci:
            if not self._sesi or self._sesi["state"] == BERHENTI:
                return {"ok": False, "alasan": "tidak ada sesi berjalan"}
            s = self._sesi
            if data.get("frame_pertama") and s["state"] != MELIHAT:
                s["state"] = MELIHAT
                s["alasan"] = "Noir melihat layar"
                if s["respons_pertama_ms"] is None:
                    s["respons_pertama_ms"] = round(
                        (time.time() - s["mulai"]) * 1000)
            elif data.get("audio_pertama") and s["state"] == MENUNGGU:
                s["state"] = MENDENGAR
                s["alasan"] = "Noir mendengar suara"
                if s["respons_pertama_ms"] is None:
                    s["respons_pertama_ms"] = round(
                        (time.time() - s["mulai"]) * 1000)
            for kunci in ("rtt_ms", "fps"):
                if isinstance(data.get(kunci), (int, float)):
                    s[kunci] = data[kunci]
            ringkas = self._ringkas()
        self.catat("telemetri", **{k: data[k] for k in
                                   ("frame_pertama", "audio_pertama",
                                    "rtt_ms", "fps") if k in data})
        return {"ok": True, **ringkas}

    def narasi(self, teks):
        """Baris narasi live dari penerima, disimpan ke catatan sesi.
        Penerima yang menyusunnya dari peristiwa asli stream."""
        teks = str(teks or "").strip()[:300]
        if not teks:
            return {"ok": False, "alasan": "narasi kosong"}
        self.catat("narasi", teks=teks)
        return {"ok": True}

    def _ringkas(self):
        s = self._sesi or {}
        return {
            "state": s.get("state", BERHENTI),
            "alasan": s.get("alasan", "stream mati"),
            "sesi": s.get("id"),
            "layar": s.get("layar", False),
            "mikrofon": s.get("mikrofon", False),
            "respons_pertama_ms": s.get("respons_pertama_ms"),
            "rtt_ms": s.get("rtt_ms"),
            "fps": s.get("fps"),
            "mime": s.get("mime"),
            "chunk": s.get("chunk", 0),
            "byte": s.get("byte", 0),
            "penerima_terkonfigurasi": self.penerima_terkonfigurasi,
            "izin_config_aman": (self.config or {}).get("izin_aman"),
        }

    def status(self):
        with self._kunci:
            return self._ringkas()
