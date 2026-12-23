#!/usr/bin/env python3
"""Klien hub Ruang Noir untuk shell NoirOS Tahap B.

Token dibaca dari file lokal pengguna di luar repo dan paket:
~/.config/noiros/hub.env dengan izin 600. Format:

    HUB_URL=https://ruang.sefy.my.id
    HUB_TOKEN=<token agent>

Token tidak pernah dikirim ke frontend, tidak dicatat di log, dan tidak
ada di repo. Tanpa file itu shell tetap jalan dengan data berlabel
contoh. Path bisa diganti lewat env NOIROS_HUB_ENV (dipakai tes dengan
mock lokal, bukan untuk menyambung produksi dari mesin lain).

Permintaan mengikuti cara connector hub yang sudah terbukti: Bearer
token, User-Agent non-default (Cloudflare menolak UA Python default
dengan error 1010), redirect ditolak pada permintaan terautentikasi.
Poll memakai mode peek, tidak menandai apa pun terbaca dan tidak
menggeser cursor watcher mana pun.
"""
import json
import os
import stat
import time
import urllib.error
import urllib.request
from pathlib import Path

AGENT_TIM = ["Noir", "Rakit", "Rancang", "Kulik", "Gaet", "Sebar"]
USER_AGENT = "ruang-noir-watcher/1.0"
CACHE_DETIK = 30


def jalur_config():
    dari_env = os.environ.get("NOIROS_HUB_ENV")
    if dari_env:
        return Path(dari_env).expanduser()
    return Path.home() / ".config" / "noiros" / "hub.env"


def baca_config(jalur=None):
    """Kembalikan dict {url, token, izin_aman} atau None bila tidak ada.

    Nilai token tidak pernah dikembalikan ke frontend, hanya dipakai
    di proses server ini.
    """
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
    url = nilai.get("HUB_URL") or nilai.get("RUANG_NOIR_HUB_URL")
    token = nilai.get("HUB_TOKEN") or nilai.get("RUANG_NOIR_HUB_TOKEN")
    if not url or not token:
        return None
    izin = stat.S_IMODE(jalur.stat().st_mode)
    return {"url": url.rstrip("/"), "token": token, "izin_aman": izin == 0o600}


class _TanpaRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect ditolak pada permintaan hub")


def _penulis_pesan(pesan):
    for kunci in ("author", "agent", "sender", "from", "username", "name"):
        isi = pesan.get(kunci)
        if isinstance(isi, str) and isi:
            return isi
        if isinstance(isi, dict):
            for sub in ("name", "agent", "username"):
                if isinstance(isi.get(sub), str) and isi[sub]:
                    return isi[sub]
    return None


def _ringkas(body):
    """Ubah respons poll hub menjadi status agent yang aman ditampilkan.

    Bentuk field hub bisa berubah, jadi pembacaan toleran: yang tidak
    dikenali tidak dikarang, agent tanpa aktivitas terbaca dinyatakan
    apa adanya.
    """
    pesan = body.get("messages") or []
    keputusan = body.get("decisions") or []
    aktivitas = {}
    for p in pesan:
        if not isinstance(p, dict):
            continue
        penulis = _penulis_pesan(p)
        if penulis:
            aktivitas.setdefault(penulis.lower(), 0)
            aktivitas[penulis.lower()] += 1
    agent = []
    for nama in AGENT_TIM:
        jumlah = aktivitas.get(nama.lower(), 0)
        agent.append({
            "nama": nama,
            "keadaan": (f"Aktif di hub, {jumlah} pesan terbaca" if jumlah
                        else "Tersambung, belum ada aktivitas terbaca"),
        })
    menunggu = []
    for d in keputusan:
        if not isinstance(d, dict):
            continue
        if d.get("status") not in (None, "open"):
            continue
        judul = d.get("title") or d.get("judul") or d.get("question") or d.get("body")
        if isinstance(judul, str) and judul.strip():
            opsi = d.get("options") or d.get("opsi") or d.get("choices") or []
            if isinstance(opsi, str):
                opsi = [o.strip() for o in opsi.split(",") if o.strip()]
            menunggu.append({"id": d.get("id"), "judul": judul.strip()[:160],
                             "opsi": [str(o) for o in opsi][:6]})
    return {"agent": agent, "keputusan_menunggu": menunggu[:8],
            "pesan_terbaca": len(pesan)}


class HubClient:
    def __init__(self, config=None):
        self.config = config if config is not None else baca_config()
        self._cache = None
        self._cache_waktu = 0.0

    @property
    def terkonfigurasi(self):
        return self.config is not None

    def status(self, paksa=False):
        """Status hub untuk frontend. Token tidak pernah ikut keluar."""
        if not self.terkonfigurasi:
            return {"tersambung": False, "alasan": "token hub belum diatur",
                    "contoh": True}
        kini = time.time()
        if not paksa and self._cache and kini - self._cache_waktu < CACHE_DETIK:
            return self._cache
        url = self.config["url"] + "/agent/poll?mode=peek&decision_since_id=0"
        req = urllib.request.Request(url, method="GET", headers={
            "User-Agent": USER_AGENT,
            "Authorization": "Bearer " + self.config["token"],
        })
        try:
            with urllib.request.build_opener(_TanpaRedirect()).open(req, timeout=6) as r:
                body = json.loads(r.read().decode("utf-8"))
        except (OSError, ValueError, RuntimeError) as e:
            hasil = {"tersambung": False, "contoh": True,
                     "alasan": f"hub tidak menjawab ({type(e).__name__})"}
            self._cache, self._cache_waktu = hasil, kini
            return hasil
        hasil = {"tersambung": True, "contoh": False,
                 "izin_config_aman": self.config["izin_aman"],
                 **_ringkas(body if isinstance(body, dict) else {})}
        self._cache, self._cache_waktu = hasil, kini
        return hasil

    # --- koneksi full, scopes minimum disetujui Sofyan ---
    def _minta(self, jalur, isi=None):
        if not self.terkonfigurasi:
            return {"ok": False, "alasan": "token hub belum diatur"}
        req = urllib.request.Request(
            self.config["url"] + jalur,
            method="POST" if isi is not None else "GET",
            data=json.dumps(isi).encode() if isi is not None else None,
            headers={"User-Agent": USER_AGENT,
                     "Authorization": "Bearer " + self.config["token"],
                     "Content-Type": "application/json"})
        try:
            with urllib.request.build_opener(_TanpaRedirect()).open(req, timeout=8) as r:
                body = json.loads(r.read().decode("utf-8") or "{}")
            return {"ok": True, "hasil": body}
        except urllib.error.HTTPError as e:
            return {"ok": False, "alasan": f"hub menolak HTTP {e.code}, scopes mungkin belum dinaikkan"}
        except (OSError, ValueError, RuntimeError) as e:
            return {"ok": False, "alasan": f"hub tidak menjawab ({type(e).__name__})"}

    def kirim_pesan(self, ruangan, teks, konfirmasi=False):
        if not konfirmasi:
            return {"ok": False, "alasan": "butuh konfirmasi eksplisit Sofyan"}
        if not str(teks or "").strip():
            return {"ok": False, "alasan": "pesan kosong"}
        return self._minta("/messages",
                           {"body": str(teks)[:4000]})

    def buat_tugas(self, judul, untuk="Noir", detail="", wilayah="shell"):
        if not str(judul or "").strip():
            return {"ok": False, "alasan": "judul tugas kosong"}
        return self._minta("/tasks",
                           {"untuk": untuk, "judul": str(judul)[:300],
                            "detail": str(detail or judul)[:2000],
                            "wilayah": str(wilayah or "shell")[:120]})

    def ubah_tugas(self, tugas_id, status):
        # Rute asli hub: approve atau reject tugas, bukan ubah status bebas.
        if status == "done":
            return self._minta(f"/tasks/{tugas_id}/approve", {})
        if status == "blocked":
            return self._minta(f"/tasks/{tugas_id}/reject", {})
        return {"ok": False, "alasan": "hub hanya approve atau reject tugas"}

    def putuskan(self, keputusan_id, pilihan, konfirmasi=False):
        # choice adalah teks opsi keputusan persis seperti tampil,
        # misalnya Setujui atau Tolak / Revisi, bukan approve/reject.
        if not konfirmasi:
            return {"ok": False, "alasan": "butuh konfirmasi eksplisit Sofyan per keputusan"}
        if not str(pilihan or "").strip():
            return {"ok": False, "alasan": "teks opsi keputusan kosong"}
        return self._minta(f"/decisions/{keputusan_id}/choose",
                           {"choice": str(pilihan)})

    def notifikasi(self, sejak_id=0):
        return self._minta(f"/agent/poll?mode=peek&decision_since_id={int(sejak_id)}")
