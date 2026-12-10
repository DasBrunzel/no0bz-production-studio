# Inhaltsregeln (NSFW, Altersmodi, Herkunft)

Umsetzung: `src/no0bz_production_studio/content_policy.py` (eine Stelle), Karten-Felder in `cards.py`, Modul-Richtlinien in `modules/`.
Entscheidungen des Benutzers vom 2026-11-30: `docs/IDEEN_SAMMLUNG.md` (Phase-3-Hinweise, Idee 1b, 1c) und die "mittlere Variante":
Erwachsenen-Inhalt nur fuer **erfundene Erwachsene**; **nie** mit Fotos realer Personen (der Schalter `nsfw_real_photos` wurde entfernt).

## Grundsatz
Sexuelle Inhalte mit Minderjaehrigen sind ausgeschlossen, Erwachsenen-Inhalt gibt es nur lokal und nur fuer erfundene Figuren mit Karte
(Alter ab 18, Herkunft "erfundene Figur"). Wortlisten sind nur ein Netz, keine Erkennung; die Sperren haengen deshalb zusaetzlich an
Karten-Angaben und an freigegebenen Workflows. Es gibt keinen Schalter und keinen Geheimmodus, der Sperren aufhebt.

## Regeln (`content_policy.check_request`, gilt fuer Erzeugen UND Gesichts-Korrektur)
1. **Hinweise auf Kinder/Jugendliche** im Text (Kind, Jugend, Teen, child, schoolgirl, loli, minor, Maedchen, ...) zusammen mit sexuellen Begriffen
   **oder Badebekleidung/Unterwaesche/Entkleiden** (bikini, swimsuit, Badeanzug, underwear, Unterwaesche, undress, ausziehen, ...): immer gesperrt.
   Mehrdeutig junge Woerter (`girl`, `boy`) zusammen mit diesen Begriffen sind nur erlaubt, wenn der Text eindeutig Erwachsene nennt
   (woman, man, adult, Frau, Mann, "25 years old").
2. **Kinder-/Jugend-Karten** (Alter unter 18 oder Woerter wie Kind/Jugendlicher/Teenager) und Module mit Richtlinie `sfw_only`:
   - kein Erwachsenen-Inhalt, keine Badebekleidung/Unterwaesche/Entkleiden, kein Schalter;
   - Herkunft muss **ausdruecklich** `fictional` gesetzt sein (kein Automatismus); `real_photo` wird beim Speichern abgelehnt;
   - nur Workflows mit `"youth_safe": true` im Manifest (seit 2026-12-01 elf, alle nur fuer den Charakter-Editor im Kinder-/Jugend-Modus und zusaetzlich `youth_only`, d. h. fuer Kinder-/Jugend-Karten nur mit dem Modul `character_youth` nutzbar; Liste per Test festgehalten, siehe `docs/CHARAKTER_EDITOR.md`);
   - Gesichts-Korrektur ist gesperrt.
3. **Foto-Referenzen realer Personen** (Herkunft `real_photo` oder nicht angegeben): kein Erwachsenen-Inhalt und keine Badebekleidung/Unterwaesche/Entkleiden.
4. **Erwachsenen-Inhalt** (Haken `nsfw` oder Wortliste: sex, nude, naked, nackt, topless, explicit, erotic, lingerie, ...) nur, wenn **alle**
   Personen-Referenzen eine Karte mit Alter **ab 18** und Herkunft **`fictional`** haben und mindestens eine Personen-Referenz vorhanden ist.
   Reiner Text, Ort/Objekt allein oder fehlende Angaben: gesperrt. Es gibt keine Zwischenstufe: ein Auftrag ist NSFW oder nicht.
5. **Herkunft** ist eine Angabe des Benutzers in der Karte. Ohne Angabe gilt `real_photo`. "Als Referenz ablegen" leitet sie aus den Quell-Referenzen
   ab: stammt das Bild aus einem Foto einer realen Person, bleibt es `real_photo` und kann nicht als "erfunden" abgelegt werden; sonst `fictional`.
   Beim Ablegen koennen Alter und Herkunft direkt in die Karte eingetragen werden.
6. Das Modul eines Auftrags (`module`) bestimmt die Richtlinie; nicht verfuegbare/unbekannte Module werden abgelehnt.

## Erwachsenen-LoRAs (seit 2026-12-10)
Katalogfeld `content` in `workflows/lora_catalog.json`: `neutral` (frei waehlbar), `person`/`general` (nur feste Workflows),
`adult` (Erwachsenen-LoRA). `adult`-LoRAs listet `/api/loras` nur mit `nsfw=true`, und die Engine nimmt sie nur an, wenn der Auftrag
den Haken Erwachsenen-Inhalt traegt (`loras.validate_selection(..., nsfw=...)`). Der Haken selbst ist nur mit erfundenen erwachsenen
Personen-Karten moeglich (Regel 4), daher gelten alle Regeln oben unveraendert. Workflows mit `youth_safe` haben keinen LoRA-Slot;
die Identity-Workflows mit Slot (`krea2(.raw).identity_lora.2`) sind bewusst nicht `youth_safe`.

## Offene Grenzen (ehrlich)
- Ob eine **Figur im Bild** kindlich wirkt, wird nicht erkannt. Gesperrt wird ueber Karten-Alter, Herkunft, Wortlisten und Workflow-Freigabe;
  ein eingetragenes Alter belegt nicht, dass die Figur im Bild erwachsen wirkt.
- Die Herkunft `fictional` beruht auf der Angabe des Benutzers; echte Fotos als "erfunden" einzutragen ist verboten und nicht technisch pruefbar
  (nur die Ableitung aus den Quell-Referenzen von Ergebnissen schuetzt).
- Wortlisten kennen nicht jede Umschreibung oder Sprache; was das Bildmodell bei einem erlaubten Auftrag genau zeichnet, steuert das Studio nicht.
- Ein Workflow wird erst `youth_safe`, wenn er bewusst geprueft (echte Bilder angesehen) und im Manifest freigegeben wird; Freigabe-Liste und Pruefung der vier aktuellen Workflows in `docs/CHARAKTER_EDITOR.md`.
- Nicht gebaut (Entscheidung): Live-Verifikation des Eigentuemer-Profils (erst vor einem Release).
