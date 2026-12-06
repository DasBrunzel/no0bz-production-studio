"""ComfyUI aus der Oberflaeche starten/stoppen. Verwaltet nur den selbst gestarteten Prozess.

- Konsolenausgabe geht in eine Datei (`.cache/comfy_console.log`), so bleibt sie auch nach einem Neustart der
  Oberflaeche lesbar; die Lese-Position ist ein Byte-Offset.
- PID-Datei (`.cache/comfy.pid`): ein von uns gestarteter Prozess wird nach einem Neustart der Oberflaeche wieder
  als "managed" erkannt (nur POSIX).
"""
import os
import shlex
import signal
import socket
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from .config import ROOT, Settings
from .errors import StudioError

CACHE = ROOT / ".cache"
LOG_FILE = CACHE / "comfy_console.log"
PID_FILE = CACHE / "comfy.pid"
MAX_LINES = 800


def port_open(host: str, port: int, timeout: float = 0.6) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


class ComfyProcess:
    def __init__(self, settings: Settings, popen=subprocess.Popen, log_file: Path = LOG_FILE, pid_file: Path = PID_FILE):
        self.s, self._popen = settings, popen
        self.log_file, self.pid_file = Path(log_file), Path(pid_file)
        self.proc = None
        self.started_at: str | None = None
        self.error: str | None = None
        self._stopping = False

    # --- Pfade ---
    def comfy_dir(self) -> Path:
        d = self.s.comfy_dir or Path.home() / "no0bz-reference-studio-comfyui" / "ComfyUI"
        if not (Path(d) / "main.py").is_file():
            raise StudioError(f"main.py nicht gefunden in {d}. Pfad in config/local.toml ([comfyui] install_dir) pruefen.")
        return Path(d)

    @staticmethod
    def venv_python(d: Path) -> Path:
        sub = ("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")
        # Wie scripts/linux/start_comfyui.sh: die Torch-2.14-Umgebung (Pose-Node, 10-s-Clips) hat Vorrang, sonst gaebe es nach dem Start ueber die Oberflaeche fehlende Nodes.
        for base in (d.parent / "venv-cu130-t214", d.parent / "venv", d / "venv", d.parent / ".venv", d / ".venv"):
            p = base.joinpath(*sub)
            if p.is_file():
                return p
        raise StudioError(f"Keine Python-venv bei {d} gefunden (erwartet: ../venv oder ./venv).")

    # --- Zustand ---
    def _pid(self) -> int | None:
        if self.proc is not None:
            return self.proc.pid if self.proc.poll() is None else None
        try:
            pid = int(self.pid_file.read_text().strip())
            if os.name != "nt" and Path(f"/proc/{pid}/cmdline").is_file() and b"main.py" in Path(f"/proc/{pid}/cmdline").read_bytes():
                return pid
        except (OSError, ValueError):
            pass
        return None

    def state(self) -> dict:
        pid = self._pid()
        reachable = port_open(self.s.comfy_host, self.s.comfy_port)
        if self.proc is not None and self.proc.poll() not in (None, 0) and not self._stopping and not reachable:
            self.error = self.error or f"ComfyUI wurde beendet (Exit-Code {self.proc.poll()}). Konsole pruefen."
        if pid and reachable:
            st = "stopping" if self._stopping else "running"
        elif pid:
            st = "stopping" if self._stopping else "starting"
        elif reachable:
            st = "external"
        else:
            st, self._stopping = "stopped", False
        return {"state": st, "managed": bool(pid), "pid": pid, "url": self.s.comfy_url,
                "started_at": self.started_at, "error": self.error}

    # --- Start/Stop ---
    def start(self, extra_args: str = "") -> dict:
        st = self.state()
        if st["state"] in ("running", "starting", "external"):
            raise StudioError("ComfyUI laeuft bereits." if st["state"] != "external"
                              else "ComfyUI laeuft bereits (nicht von der Oberflaeche gestartet).")
        d = self.comfy_dir()
        py = self.venv_python(d)
        try:
            extra = shlex.split(extra_args or "")
        except ValueError:
            raise StudioError("Zusatzargumente nicht lesbar (Anfuehrungszeichen pruefen).")
        cmd = [str(py), "main.py", "--listen", self.s.comfy_host, "--port", str(self.s.comfy_port),
               "--preview-method", "auto", *extra]
        CACHE.mkdir(parents=True, exist_ok=True)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        logf = open(self.log_file, "wb")
        logf.write(f"[Studio] {datetime.now():%H:%M:%S} Starte: {' '.join(cmd)}\n".encode())
        logf.flush()
        kw = {"start_new_session": True} if os.name != "nt" else {"creationflags": 0x00000200}
        self.error, self._stopping = None, False
        self.proc = self._popen(cmd, cwd=str(d), stdout=logf, stderr=subprocess.STDOUT,
                                env={**os.environ, "PYTHONUNBUFFERED": "1"}, **kw)
        logf.close()
        self.started_at = datetime.now().isoformat(timespec="seconds")
        self.pid_file.write_text(str(self.proc.pid))
        return self.state()

    def stop(self, wait: float = 20.0) -> dict:
        pid = self._pid()
        if not pid:
            st = self.state()
            if st["state"] == "external":
                raise StudioError("Diese ComfyUI wurde nicht von der Oberflaeche gestartet und wird nicht beendet.")
            return st
        self._stopping = True
        self._terminate(pid, signal.SIGTERM if os.name != "nt" else None)
        deadline = time.time() + wait
        while time.time() < deadline:
            if not self._alive(pid):
                break
            time.sleep(0.3)
        else:
            self._terminate(pid, signal.SIGKILL if os.name != "nt" else None, force=True)
            time.sleep(0.5)
        if self.proc is not None:
            self.proc.poll()
        self.proc = None
        try:
            self.pid_file.unlink()
        except OSError:
            pass
        self._append_log("[Studio] ComfyUI beendet.")
        return self.state()

    def _alive(self, pid: int) -> bool:
        if self.proc is not None and self.proc.pid == pid:
            return self.proc.poll() is None
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False

    @staticmethod
    def _terminate(pid: int, sig, force: bool = False):
        try:
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(pid), "/T"] + (["/F"] if force else []), capture_output=True)
            else:
                os.killpg(os.getpgid(pid), sig)
        except (ProcessLookupError, PermissionError, OSError):
            pass

    def _append_log(self, text: str):
        try:
            with open(self.log_file, "ab") as f:
                f.write((text + "\n").encode())
        except OSError:
            pass

    # --- Konsole ---
    def log(self, since: int = 0) -> dict:
        """Neue Zeilen ab Byte-Offset `since`. `next` ist der neue Offset."""
        try:
            size = self.log_file.stat().st_size
        except OSError:
            return {"lines": [], "next": 0}
        if since > size or since < 0:
            since = 0
        with open(self.log_file, "rb") as f:
            f.seek(since)
            data = f.read(512 * 1024)
        end = since + len(data)
        cut = max(data.rfind(b"\n"), data.rfind(b"\r"))
        if cut == -1:
            return {"lines": [], "next": since}
        chunk, end = data[:cut + 1], since + cut + 1
        text = chunk.decode("utf-8", "replace")
        lines = [t for t in text.replace("\r\n", "\n").replace("\r", "\n").split("\n") if t.strip()]
        out = [{"n": i, "text": t} for i, t in enumerate(lines[-MAX_LINES:])]
        return {"lines": out, "next": end}
