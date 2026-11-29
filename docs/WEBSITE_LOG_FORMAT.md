# Format der WEBSITE-LOG.md

Jeder Eintrag:

```
## YYYY-MM-DD – Titel
- System: CachyOS | Windows 11
- Werkzeuge: (tatsaechlich verwendet)
- Ergebnis:
- Schwierigkeiten:
- Entscheidungen:
- Bildvorschlaege: (Dateiname in website-assets/ oder Beschreibung)
```

Verboten: Passwoerter, Tokens, private IP-Adressen, interne Server-/NAS-Pfade.

## Theoretische API-Kosten (optional, bei Meilensteinen)
Zeile im Eintrag: `- Kosten (theoretisch):` mit Werkzeug, Modell, Sessions, USD und Tokens laut `npx ccusage@latest session --json` (nur Sessions des Projekts, nach Projektordner gefiltert). Hinweis, dass die Summe nach API-Listenpreisen berechnet ist und nicht tatsaechlich in Rechnung gestellt wurde. Auswertungen je Rechner getrennt (CachyOS / Windows 11), Rohdaten unter `reports/ccusage/`.
