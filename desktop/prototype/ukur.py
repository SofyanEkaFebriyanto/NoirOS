#!/usr/bin/env python3
"""Ukur RSS dan CPU idle proses shell NoirOS dari /proc.

Membaca run.json yang ditulis server.py, menjumlah RSS server dan
seluruh pohon proses browser, lalu sampling CPU 10 detik. Angka apa
adanya, target spek: RAM idle di bawah 350 MB, CPU idle di bawah
2 persen satu core.
"""
import json
import os
import time
from pathlib import Path

RUN = Path.home() / ".cache" / "noiros-prototype" / "run.json"
UKUR = Path.home() / ".cache" / "noiros-prototype" / "ukur.jsonl"
HZ = os.sysconf("SC_CLK_TCK")


def pohon(pid):
    """pid plus semua keturunannya dari /proc."""
    anak = {}
    for entri in Path("/proc").iterdir():
        if not entri.name.isdigit():
            continue
        try:
            stat = (entri / "stat").read_text().rsplit(") ", 1)[1].split()
            anak.setdefault(int(stat[1]), []).append(int(entri.name))
        except (OSError, IndexError, ValueError):
            continue
    hasil, tumpuk = [], [pid]
    while tumpuk:
        p = tumpuk.pop()
        hasil.append(p)
        tumpuk.extend(anak.get(p, []))
    return hasil


def rss_kb(pid):
    try:
        for baris in (Path("/proc") / str(pid) / "status").read_text().splitlines():
            if baris.startswith("VmRSS:"):
                return int(baris.split()[1])
    except OSError:
        pass
    return 0


def pss_kb(pid):
    """PSS membagi halaman bersama antar proses, lebih adil dari RSS
    untuk pohon proses browser. Nol bila smaps tidak terbaca."""
    try:
        for baris in (Path("/proc") / str(pid) / "smaps_rollup").read_text().splitlines():
            if baris.startswith("Pss:"):
                return int(baris.split()[1])
    except OSError:
        pass
    return 0


def cpu_ticks(pid):
    try:
        stat = (Path("/proc") / str(pid) / "stat").read_text().rsplit(") ", 1)[1].split()
        return int(stat[11]) + int(stat[12])  # utime + stime
    except (OSError, IndexError, ValueError):
        return 0


def main():
    if not RUN.is_file():
        raise SystemExit("Shell tidak terdeteksi jalan. Jalankan ./jalankan.sh dulu.")
    run = json.loads(RUN.read_text())
    pids = pohon(run["pid"])
    rss = sum(rss_kb(p) for p in pids)
    pss = sum(pss_kb(p) for p in pids)
    print(f"Proses shell: {len(pids)} proses (server pid {run['pid']} plus browser)")
    print(f"RAM idle (PSS total): {pss / 1024:.1f} MB  (target di bawah 350 MB)")
    print(f"RAM idle (RSS total): {rss / 1024:.1f} MB  (RSS menghitung halaman bersama berulang)")
    print("Sampling CPU idle 10 detik, jangan sentuh shell...")
    awal = sum(cpu_ticks(p) for p in pohon(run["pid"]))
    t0 = time.time()
    time.sleep(10)
    akhir = sum(cpu_ticks(p) for p in pohon(run["pid"]))
    detik = time.time() - t0
    persen = (akhir - awal) / HZ / detik * 100
    print(f"CPU idle: {persen:.2f}% satu core  (target di bawah 2%)")
    if UKUR.is_file():
        baris = [json.loads(b) for b in UKUR.read_text().splitlines() if b.strip()]
        launcher = [b["launcher_ms"] for b in baris if "launcher_ms" in b]
        if launcher:
            print(f"Waktu buka launcher tercatat: {launcher} ms  (target di bawah 150 ms)")


if __name__ == "__main__":
    main()
