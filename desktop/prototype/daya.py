#!/usr/bin/env python3
"""Profil daya dan kontrol sistem NoirOS Tahap B, tanpa sudo.

Profil Hemat/Seimbang/Performa disambungkan ke power-profiles-daemon
lewat powerprofilesctl (D-Bus, pengguna biasa, tanpa sudo di Fedora
KDE). Pemetaan: hemat ke power-saver, seimbang ke balanced, performa
ke performance. PL1 timer dan batas daya firmware tidak disentuh.

Kontrol Control Center yang bisa asli tanpa sudo: Wi-Fi lewat nmcli,
Bluetooth lewat bluetoothctl, brightness lewat brightnessctl, volume
lewat wpctl atau pactl. Perintah yang tidak ditemukan dilaporkan
belum tersambung, shell memberi label contoh, tidak berpura-pura.

Semua perintah dari whitelist tetap, tanpa shell=True, argumen tetap
atau angka yang divalidasi rentangnya.
"""
import shutil
import subprocess

PETA_PROFIL = {"hemat": "power-saver", "seimbang": "balanced",
               "performa": "performance"}
PETA_BALIK = {v: k for k, v in PETA_PROFIL.items()}


def _jalan(perintah, timeout=4):
    try:
        hasil = subprocess.run(perintah, capture_output=True, text=True,
                               timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return hasil


def profil_sistem():
    """Profil power-profiles-daemon saat ini, atau None bila tidak ada."""
    alat = shutil.which("powerprofilesctl")
    if not alat:
        return None
    hasil = _jalan([alat, "get"])
    if hasil is None or hasil.returncode != 0:
        return None
    nama = hasil.stdout.strip()
    return PETA_BALIK.get(nama, nama or None)


def terapkan_profil(profil):
    """Terapkan profil shell ke sistem. Hasil jujur, tidak dikarang."""
    if profil not in PETA_PROFIL:
        return {"ok": False, "alasan": f"profil {profil} tidak dikenal"}
    alat = shutil.which("powerprofilesctl")
    if not alat:
        return {"ok": False, "tersambung": False,
                "alasan": "powerprofilesctl tidak ditemukan, profil sistem belum tersambung"}
    hasil = _jalan([alat, "set", PETA_PROFIL[profil]])
    if hasil is None or hasil.returncode != 0:
        rincian = (hasil.stderr.strip()[:160] if hasil else "tidak menjawab")
        return {"ok": False, "tersambung": True,
                "alasan": f"power-profiles-daemon menolak: {rincian}"}
    return {"ok": True, "tersambung": True, "profil_sistem": PETA_PROFIL[profil]}


def kemampuan():
    """Kontrol mana yang perintahnya ada di mesin ini."""
    return {
        "profil_daya": bool(shutil.which("powerprofilesctl")),
        "wifi": bool(shutil.which("nmcli")),
        "bluetooth": bool(shutil.which("bluetoothctl")),
        "brightness": bool(shutil.which("brightnessctl")),
        "volume": bool(shutil.which("wpctl") or shutil.which("pactl")),
    }


def _angka(nilai, bawah, atas):
    try:
        n = int(round(float(nilai)))
    except (TypeError, ValueError):
        return None
    return max(bawah, min(atas, n))


def kontrol(aksi, nilai):
    """Satu aksi Control Center dari whitelist. Nilai divalidasi."""
    if aksi == "wifi":
        alat = shutil.which("nmcli")
        if not alat:
            return {"ok": False, "alasan": "nmcli tidak ditemukan, Wi-Fi belum tersambung"}
        perintah = [alat, "radio", "wifi", "on" if nilai else "off"]
    elif aksi == "bluetooth":
        alat = shutil.which("bluetoothctl")
        if not alat:
            return {"ok": False, "alasan": "bluetoothctl tidak ditemukan, Bluetooth belum tersambung"}
        perintah = [alat, "power", "on" if nilai else "off"]
    elif aksi == "brightness":
        persen = _angka(nilai, 5, 100)
        alat = shutil.which("brightnessctl")
        if persen is None:
            return {"ok": False, "alasan": "nilai brightness tidak valid"}
        if not alat:
            return {"ok": False, "alasan": "brightnessctl tidak ditemukan, brightness belum tersambung"}
        perintah = [alat, "set", f"{persen}%"]
    elif aksi == "volume":
        persen = _angka(nilai, 0, 100)
        if persen is None:
            return {"ok": False, "alasan": "nilai volume tidak valid"}
        wpctl = shutil.which("wpctl")
        pactl = shutil.which("pactl")
        if wpctl:
            perintah = [wpctl, "set-volume", "@DEFAULT_AUDIO_SINK@", f"{persen}%"]
        elif pactl:
            perintah = [pactl, "set-sink-volume", "@DEFAULT_SINK@", f"{persen}%"]
        else:
            return {"ok": False, "alasan": "wpctl dan pactl tidak ditemukan, volume belum tersambung"}
    else:
        return {"ok": False, "alasan": f"aksi {aksi} tidak ada di whitelist"}
    hasil = _jalan(perintah)
    if hasil is None or hasil.returncode != 0:
        rincian = (hasil.stderr.strip() or hasil.stdout.strip())[:160] if hasil else "tidak menjawab"
        return {"ok": False, "alasan": f"{perintah[0].rsplit('/', 1)[-1]} gagal: {rincian}"}
    return {"ok": True, "perintah": perintah[0].rsplit("/", 1)[-1]}
