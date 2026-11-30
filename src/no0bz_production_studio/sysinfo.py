"""Systemauslastung fuer die Startseite. Zunaechst nur Linux (/proc, /sys, nvidia-smi); sonst `supported: false`."""
import shutil
import subprocess
import sys
import time
from pathlib import Path

_prev: dict = {}


def supported() -> bool:
    return sys.platform.startswith("linux")


def _cpu_pct() -> float | None:
    try:
        f = Path("/proc/stat").read_text().splitlines()[0].split()[1:]
        v = [int(x) for x in f]
        idle, total = v[3] + v[4], sum(v)
    except (OSError, ValueError, IndexError):
        return None
    old = _prev.get("cpu")
    _prev["cpu"] = (idle, total)
    if not old or total == old[1]:
        return None
    return round(100 * (1 - (idle - old[0]) / (total - old[1])), 1)


def _mem() -> dict | None:
    try:
        m = {}
        for line in Path("/proc/meminfo").read_text().splitlines():
            k, v = line.split(":", 1)
            m[k] = int(v.split()[0]) * 1024
        return {"total": m["MemTotal"], "used": m["MemTotal"] - m["MemAvailable"]}
    except (OSError, KeyError, ValueError):
        return None


def _cpu_temp() -> float | None:
    try:
        best = None
        for hw in Path("/sys/class/hwmon").glob("hwmon*"):
            name = (hw / "name").read_text().strip() if (hw / "name").is_file() else ""
            if name in ("k10temp", "coretemp", "zenpower", "cpu_thermal"):
                for t in sorted(hw.glob("temp*_input")):
                    v = int(t.read_text()) / 1000
                    if name == "k10temp" and not t.name.startswith("temp1"):
                        continue
                    best = v if best is None else max(best, v)
        return round(best, 1) if best is not None else None
    except (OSError, ValueError):
        return None


def _gpu() -> dict | None:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None
    try:
        out = subprocess.run([exe, "--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu",
                              "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=3).stdout.strip().splitlines()[0]
        n, u, mu, mt, t = [x.strip() for x in out.split(",")]
        return {"name": n, "util_pct": float(u), "mem_used": int(float(mu)) * 2**20, "mem_total": int(float(mt)) * 2**20, "temp_c": float(t)}
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return None


def _disk_io() -> dict | None:
    """Lesen/Schreiben in Bytes pro Sekunde (Summe aller ganzen Laufwerke, Differenz zum letzten Aufruf)."""
    try:
        r = w = 0
        for line in Path("/proc/diskstats").read_text().splitlines():
            p = line.split()
            name = p[2]
            if name.startswith(("loop", "ram", "dm-", "zram")) or (name[-1].isdigit() and not name.startswith("nvme")) or ("p" in name[4:] and name.startswith("nvme")):
                continue
            r += int(p[5]) * 512
            w += int(p[9]) * 512
    except (OSError, ValueError, IndexError):
        return None
    now, old = time.time(), _prev.get("io")
    _prev["io"] = (now, r, w)
    if not old or now == old[0]:
        return None
    return {"read_bps": int((r - old[1]) / (now - old[0])), "write_bps": int((w - old[2]) / (now - old[0]))}


def snapshot(data_dir: Path) -> dict:
    if not supported():
        return {"supported": False, "note": "Systemauslastung gibt es zunaechst nur unter Linux."}
    try:
        du = shutil.disk_usage(data_dir)
        disk = {"total": du.total, "used": du.used, "free": du.free}
    except OSError:
        disk = None
    return {"supported": True, "cpu_pct": _cpu_pct(), "cpu_temp_c": _cpu_temp(), "mem": _mem(), "gpu": _gpu(),
            "disk_io": _disk_io(), "disk": disk}
