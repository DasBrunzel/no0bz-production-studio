"""Netzwerk-Sicherheit: erlaubte Adressen fuer Ollama im eigenen Netz und Anmeldung fuer den Netzzugriff.

Ollama-Texte (Szenenbeschreibungen) duerfen nur an Rechner im eigenen Netz gehen: Loopback, private Adressen, Tailscale (100.64.0.0/10)
oder Namen ohne oeffentliche Domain (einteilig, .local, .lan, .home.arpa, .internal, .ts.net). Oeffentliche Adressen sind gesperrt.
"""
import hashlib
import hmac
import ipaddress
import json
import os
import secrets
import time
from pathlib import Path
from urllib.parse import urlparse

from .config import ROOT
from .errors import StudioError

AUTH_FILE = ROOT / "config" / "auth.json"
LOCAL_SUFFIXES = (".local", ".lan", ".home.arpa", ".internal", ".ts.net")
CGNAT = ipaddress.ip_network("100.64.0.0/10")  # Tailscale
SESSION_SECONDS = 12 * 3600
PBKDF2_ROUNDS = 600_000
LOOPBACK = ("127.0.0.1", "localhost", "::1", "[::1]", "testserver")


def _is_private_host(host: str) -> bool:
    try:
        ip = ipaddress.ip_address(host.strip("[]"))
        return ip.is_loopback or ip.is_private or ip.is_link_local or ip in CGNAT
    except ValueError:
        h = host.lower().rstrip(".")
        return h == "localhost" or "." not in h or h.endswith(LOCAL_SUFFIXES)


def check_ollama_url(url: str) -> str:
    """Adresse aus config/local.toml: http://HOST:PORT im eigenen Netz, ohne Zugangsdaten, Pfad und Query."""
    try:
        u = urlparse(str(url).strip())
        host, port = u.hostname, u.port
    except ValueError:
        raise StudioError("Ungueltige Ollama-Adresse in config/local.toml.")
    if (u.scheme != "http" or not host or not port or u.username is not None or u.password is not None
            or u.path not in ("", "/") or u.params or u.query or u.fragment):
        raise StudioError("Ollama-Adresse: http://HOST:PORT ohne Zugangsdaten und Pfad.")
    if not _is_private_host(host):
        raise StudioError("Ollama-Adresse ist nicht im eigenen Netz (private Adresse, Tailscale oder lokaler Name). "
                          "Szenentexte duerfen das eigene Netz nicht verlassen.")
    return f"http://{'[' + host + ']' if ':' in host else host}:{port}"


def host_only(header: str) -> str:
    """Host-Teil eines Host-/Origin-Werts ohne Port (IPv6 in eckigen Klammern bleibt erhalten)."""
    h = (header or "").strip().lower()
    h = h.split("://", 1)[-1].split("/", 1)[0]
    if h.startswith("["):
        return h.split("]", 1)[0] + "]"
    return h.split(":")[0]


class AuthStore:
    """Passwort (PBKDF2) und Sitzungsschluessel in config/auth.json (nicht versioniert). Sitzungen sind signierte, befristete Cookies."""

    def __init__(self, file: Path = AUTH_FILE, rounds: int = PBKDF2_ROUNDS):
        self.file, self.rounds = Path(file), rounds
        self._fails: dict[str, list[float]] = {}

    def _load(self) -> dict:
        try:
            return json.loads(self.file.read_text("utf-8")) if self.file.is_file() else {}
        except (ValueError, OSError):
            return {}

    def configured(self) -> bool:
        d = self._load()
        return bool(d.get("hash") and d.get("salt") and d.get("secret"))

    def set_password(self, password: str) -> None:
        if len(password) < 10:
            raise StudioError("Das Passwort braucht mindestens 10 Zeichen.")
        salt = secrets.token_hex(16)
        h = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), self.rounds).hex()
        self.file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.file.with_name(self.file.name + ".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump({"salt": salt, "hash": h, "rounds": self.rounds, "secret": secrets.token_hex(32)}, f)
        os.replace(tmp, self.file)  # neues Geheimnis: alte Sitzungen verfallen

    def throttled(self, who: str) -> int:
        """Sekunden bis zum naechsten Versuch (0 = frei): 5 Fehlversuche in 5 Minuten sperren fuer 5 Minuten."""
        now = time.time()
        fails = [t for t in self._fails.get(who, []) if now - t < 300]
        self._fails[who] = fails
        return int(300 - (now - fails[-1])) if len(fails) >= 5 else 0

    def login(self, who: str, password: str) -> str:
        wait = self.throttled(who)
        if wait:
            raise StudioError(f"Zu viele Fehlversuche. Bitte in {wait} Sekunden erneut versuchen.")
        d = self._load()
        if not self.configured():
            raise StudioError("Es ist noch kein Passwort eingerichtet (python -m no0bz_production_studio.cli set-password).")
        h = hashlib.pbkdf2_hmac("sha256", str(password).encode(), bytes.fromhex(d["salt"]), int(d.get("rounds", self.rounds))).hex()
        if not hmac.compare_digest(h, d["hash"]):
            self._fails.setdefault(who, []).append(time.time())
            raise StudioError("Passwort falsch.")
        self._fails.pop(who, None)
        return self.make_token()

    def make_token(self, expires: float | None = None) -> str:
        exp = int(expires if expires is not None else time.time() + SESSION_SECONDS)
        body = f"{exp}.{secrets.token_hex(8)}"
        return f"{body}.{self._sign(body)}"

    def _sign(self, body: str) -> str:
        return hmac.new(bytes.fromhex(self._load().get("secret", "00")), body.encode(), hashlib.sha256).hexdigest()

    def valid(self, token: str | None) -> bool:
        if not token or not self.configured():
            return False
        try:
            body, sig = token.rsplit(".", 1)
            exp = int(body.split(".", 1)[0])
        except ValueError:
            return False
        return hmac.compare_digest(sig, self._sign(body)) and exp > time.time()

