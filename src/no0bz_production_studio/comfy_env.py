"""Umgebung einer Generierung fuers Protokoll: ComfyUI-/Torch-/Python-Version und die benutzten Custom Nodes samt Git-Stand.

Reproduzierbarkeit: Ein Bild laesst sich nur nachbauen, wenn bekannt ist, mit welcher ComfyUI-Version und welchen
Custom-Node-Staenden es entstand. Alles hier ist rein lesend und darf nie einen Auftrag scheitern lassen.
"""
from __future__ import annotations

from pathlib import Path

ENV_VERSION = 1   # Format von meta["environment"]


def git_commit(node_dir: Path) -> str | None:
    """Voller Commit-Hash eines Git-Ordners (liest .git/HEAD, ohne git aufzurufen); None, wenn kein Git-Stand lesbar ist."""
    try:
        git = Path(node_dir) / ".git"
        if git.is_file():   # Worktree/Submodule: "gitdir: <pfad>"
            git = (Path(node_dir) / git.read_text().split(":", 1)[1].strip()).resolve()
        head = (git / "HEAD").read_text().strip()
        if not head.startswith("ref:"):
            return head or None
        ref = head.split(":", 1)[1].strip()
        f = git / ref
        if f.is_file():
            return f.read_text().strip() or None
        packed = git / "packed-refs"
        if packed.is_file():
            for line in packed.read_text().splitlines():
                if line.endswith(" " + ref):
                    return line.split()[0]
    except (OSError, IndexError, ValueError):
        pass
    return None


class ComfyEnv:
    """Sammelt die Umgebungsangaben; merkt sich die Zuordnung Node-Klasse -> Custom-Node-Ordner."""

    def __init__(self, client, comfy_dir: Path | None = None):
        self.client, self.comfy_dir = client, Path(comfy_dir) if comfy_dir else None
        self._modules: dict[str, str] = {}   # Klasse -> python_module (z. B. "custom_nodes.ComfyUI-GGUF")

    def _module_map(self, classes: set[str]) -> dict[str, str]:
        missing = classes - set(self._modules)
        if missing:
            info = self.client.object_info()
            for c in classes:
                mod = (info.get(c) or {}).get("python_module")
                if mod:
                    self._modules[c] = mod
        return {c: self._modules[c] for c in classes if c in self._modules}

    def snapshot(self, class_types: set[str]) -> dict:
        env: dict = {"format": ENV_VERSION}
        try:
            sysinfo = self.client.status().get("system", {})
            env.update({"comfyui_version": sysinfo.get("comfyui_version"), "pytorch": sysinfo.get("pytorch_version"),
                        "python": (sysinfo.get("python_version") or "").split(" ")[0] or None})
        except Exception as e:   # ComfyUI-Antwort ohne diese Felder oder Fehler: nichts erfinden
            env["comfyui_version"] = None
            env["error"] = str(e)[:200]
        nodes: dict[str, dict] = {}
        try:
            for cls, mod in self._module_map(class_types).items():
                parts = mod.split(".")
                if parts[0] != "custom_nodes" or len(parts) < 2:
                    continue   # eingebauter Node (nodes, comfy_extras ...): gehoert zur ComfyUI-Version
                name = parts[1]
                n = nodes.setdefault(name, {"name": name, "classes": []})
                n["classes"].append(cls)
        except Exception as e:
            env["nodes_error"] = str(e)[:200]
        out = []
        for name in sorted(nodes):
            commit = git_commit(self.comfy_dir / "custom_nodes" / name) if self.comfy_dir else None
            out.append({"name": name, "commit": commit, "classes": sorted(nodes[name]["classes"])})
        env["custom_nodes"] = out
        return env
