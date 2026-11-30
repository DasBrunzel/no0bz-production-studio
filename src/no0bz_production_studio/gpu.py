"""GPU-Erkennung (VRAM) ohne feste Annahmen: erst ComfyUI-Status, dann nvidia-smi."""
import shutil
import subprocess


def from_comfy_stats(stats: dict | None) -> dict | None:
    try:
        dev = stats["devices"][0]
        total = dev.get("vram_total")
        if total:
            return {"name": dev.get("name", "GPU"), "vram_gb": round(total / 2**30, 1), "source": "comfyui"}
    except (KeyError, IndexError, TypeError):
        pass
    return None


def from_nvidia_smi(run=subprocess.run) -> dict | None:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None
    try:
        out = run([exe, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                  capture_output=True, text=True, timeout=8).stdout.strip().splitlines()[0]
        name, mem = [x.strip() for x in out.rsplit(",", 1)]
        return {"name": name, "vram_gb": round(float(mem) / 1024, 1), "source": "nvidia-smi"}
    except Exception:
        return None


def detect(comfy_stats: dict | None = None) -> dict | None:
    return from_comfy_stats(comfy_stats) or from_nvidia_smi()


def tier(vram_gb: float | None) -> str:
    """Grobe Klasse fuer die Workflow-Auswahl: '8', '12', '16', '24+' (unbekannt -> '8')."""
    if not vram_gb:
        return "8"
    return "8" if vram_gb <= 10.5 else "12" if vram_gb <= 14.5 else "16" if vram_gb <= 20.5 else "24+"
