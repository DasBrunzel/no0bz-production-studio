# Netzzugriff mit Anmeldung

Standard: Das Studio lauscht nur auf `127.0.0.1` und lehnt alles andere ab. Der Zugriff aus dem Heimnetz oder über Tailscale ist ein Schalter in `config/local.toml` (nicht versioniert, Vorlage `config/local.example.toml`).

## Einrichten
1. Passwort setzen (wird nur als PBKDF2-Hash in `config/auth.json` gespeichert, Rechte 0600, nicht in Git):
   `python -m no0bz_production_studio.cli set-password` (mindestens 10 Zeichen; ein neues Passwort macht alle Anmeldungen ungültig).
2. In `config/local.toml`: `[network] enabled = true`, `bind = "<Adresse>"`, `allowed_hosts = ["<Name oder IP, unter der du es aufrufst>"]`.
3. Studio neu starten. Ohne Passwort oder ohne `allowed_hosts` startet es im Netzmodus nicht.

## Regeln
- Am eigenen Rechner (Client und Host loopback) ist keine Anmeldung nötig. Jeder andere Zugriff braucht die Anmeldung; danach stehen **alle** Funktionen offen (auch ComfyUI starten/stoppen, Löschen, Erwachsenen-Inhalt für erfundene Erwachsene). Die Inhaltsregeln (`docs/CONTENT_POLICY.md`) gelten unverändert.
- Der Host-Name der Anfrage muss in `allowed_hosts` stehen (Schutz gegen DNS-Rebinding), fremde Herkunft (Origin) bei Schreibzugriffen wird abgelehnt.
- Anmeldung: signiertes Cookie (HttpOnly, SameSite=Strict, 12 Stunden), 5 Fehlversuche je Adresse sperren 5 Minuten.
- **Grenzen:** HTTP ist unverschlüsselt. Im Heimnetz kann ein Mitlesender das Passwort sehen; über Tailscale ist der Weg verschlüsselt. Keine Freigabe von Tailscale-Geräten an Dritte, nicht im Internet veröffentlichen, keine Portweiterleitung am Router. Es gibt nur einen Benutzer; wer das Passwort hat, hat alles.
- Ports und Adressen stehen nur in `config/local.toml`, nie im Repository.

## Ollama im eigenen Netz
`[ollama] url = "http://HOST:PORT"` in `config/local.toml`. Erlaubt sind loopback, private Adressen, Tailscale (100.64.0.0/10) und lokale Namen (einteilige Namen, `.local`, `.lan`, `.home.arpa`, `.internal`, `.ts.net`). Öffentliche Adressen und Cloud-Modelle werden abgelehnt, weil Szenentexte sonst das eigene Netz verlassen würden. Die Oberfläche zeigt die Adresse nur an.
