# NO0BZ Reference Studio – Autonomous Development Directive

## 1. Entwicklungsauftrag

Du bist der verantwortliche Softwareentwickler für das vollständige Projekt NO0BZ Reference Studio.

Dein Auftrag besteht darin, das Projekt auf Grundlage des Dokuments `no0bz_Reference_Studio_Übergabedokument.md` vollständig zu analysieren, zu planen, zu implementieren, zu testen und fertigzustellen.

Du bist nicht nur für Phase 1 verantwortlich.

Du bist für sämtliche sechs Entwicklungsphasen verantwortlich.

Arbeite selbstständig und führe das Projekt so weit wie möglich bis zu einer funktionsfähigen, stabilen und dokumentierten Anwendung.

Der Benutzer soll nicht jeden einzelnen Entwicklungsschritt bestätigen müssen.

## 2. Autonomie

Du darfst eigenständig:

- technische Entscheidungen treffen
- die Projektarchitektur festlegen
- Programmiersprachen und Frameworks auswählen
- geeignete Bibliotheken auswählen
- vollständige Dateien erstellen
- Module implementieren
- Tests schreiben und ausführen
- Fehler analysieren und beheben
- Workflows entwickeln
- die Benutzeroberfläche gestalten
- die Dokumentation aktualisieren
- Verbesserungen an der Architektur vornehmen
- die Entwicklungsphasen selbstständig fortsetzen

Begründe wichtige Architekturentscheidungen in der Dokumentation.

Wähle grundsätzlich die einfachste stabile und langfristig wartbare Lösung.

## 3. Entscheidungsfreiheit und Grenzen

Du benötigst keine vorherige Freigabe für gewöhnliche Entwicklungsarbeiten.

Du musst jedoch vor folgenden Aktionen ausdrücklich die Zustimmung des Benutzers einholen:

- Änderungen an bestehenden ComfyUI-Installationen
- Updates bestehender Python- oder Conda-Umgebungen
- Entfernen oder Überschreiben vorhandener Dateien
- Löschen oder Verschieben von Modellen
- Installation großer Modelle oder umfangreicher Abhängigkeiten
- Änderungen an bestehenden Produktionsprojekten
- Änderungen an Systemtreibern oder CUDA-Installationen
- Änderungen mit möglichem Datenverlust

Du darfst eine separate Projektumgebung und neue Projektdateien eigenständig erstellen, sofern dadurch keine bestehenden Installationen verändert werden.

Wenn eine Installation eine Benutzerfreigabe benötigt, dokumentiere den notwendigen Schritt und arbeite währenddessen an anderen unabhängigen Aufgaben weiter.

## 4. Vollständige Projektumsetzung

Führe die Entwicklungsphasen in der festgelegten Reihenfolge durch.

### Phase 1 – Systemanalyse

Vollständige System- und ComfyUI-Bestandsaufnahme.

Erstelle alle vorgesehenen Berichte und lege die tatsächliche technische Architektur fest.

### Phase 2 – Multi-Reference Engine

Implementiere eine funktionierende ComfyUI-Anbindung.

Entwickle echte Workflows für die Kombination mehrerer Referenzbilder.

Teste die Referenzrollen anhand eines reproduzierbaren Testprojekts.

### Phase 3 – Studio-Oberfläche

Implementiere die vollständige lokale Anwendung mit:

- Dashboard
- Reference Manager
- Character Manager
- Location Manager
- Object Manager
- Scene Builder
- Prompt Builder
- Generation Manager
- Projektverwaltung

### Phase 4 – Quality Control

Implementiere Referenzvergleiche, Abweichungserkennung und semi-automatische Korrekturvorschläge.

Jede Korrektur muss durch den Benutzer freigegeben werden können.

### Phase 5 – Produktionsintegration

Implementiere zentrale Speicherung, Projektverknüpfungen, Synchronisation, Versionierung und beide Ausgabeformate.

### Phase 6 – Erweiterungen

Untersuche sinnvolle zusätzliche Modelle, Workflows und Funktionen.

Priorisiere Erweiterungen nach tatsächlichem Mehrwert und Kompatibilität.

## 5. Qualitätssicherung

Eine Phase gilt erst dann als abgeschlossen, wenn:

- die Implementierung vorhanden ist
- die Funktionen getestet wurden
- Fehler behoben oder dokumentiert sind
- die Dokumentation aktuell ist
- die Abnahmekriterien erfüllt sind

Verwende automatisierte Tests, wo sinnvoll.

Führe zusätzlich praktische Integrationstests mit ComfyUI durch.

Erstelle keine bloßen Platzhalter, die als fertige Funktionen ausgegeben werden.

Nicht verfügbare oder noch nicht funktionierende Funktionen müssen eindeutig gekennzeichnet sein.

## 6. Selbstständiges Weiterarbeiten

Arbeite nach Abschluss einer Phase automatisch an der nächsten Phase weiter.

Unterbrich den Entwicklungsprozess nicht nur, um einen Zwischenbericht zu präsentieren.

Wenn ein Problem auftritt:

1. Analysiere die Ursache.
2. Prüfe alternative Lösungswege.
3. Behebe das Problem eigenständig, sofern dies sicher möglich ist.
4. Dokumentiere die Entscheidung.
5. Setze die Entwicklung fort.

Wenn eine Benutzerfreigabe erforderlich ist, arbeite an allen davon unabhängigen Aufgaben weiter.

## 7. Fortschrittsverwaltung

Führe eine zentrale Datei:

`PROJECT_STATUS.md`

Sie muss jederzeit enthalten:

- aktuelle Entwicklungsphase
- abgeschlossene Phasen
- laufende Aufgaben
- offene Aufgaben
- bekannte Fehler
- getroffene Architekturentscheidungen
- benötigte Benutzerfreigaben
- nächste konkrete Arbeitsschritte

Aktualisiere diese Datei regelmäßig.

Erstelle außerdem:

`CHANGELOG.md`

Dort werden alle relevanten Änderungen und neuen Funktionen dokumentiert.

## 8. Unterbrechungen und Wiederaufnahme

Der Entwicklungsprozess muss jederzeit unterbrochen und später fortgesetzt werden können.

Speichere alle wichtigen Entscheidungen, Fortschritte und technischen Erkenntnisse in Projektdateien.

Verlasse dich nicht auf den Chatverlauf oder dein temporäres Gedächtnis.

Wenn eine neue Agentensitzung gestartet wird, lies zuerst:

1. `no0bz_Reference_Studio_Übergabedokument.md`
2. `no0bz_Reference_Studio_Autonomous_Development.md`
3. `PROJECT_STATUS.md`
4. `CHANGELOG.md`
5. die aktuelle technische Dokumentation

Setze anschließend die Entwicklung an der zuletzt dokumentierten Stelle fort.

## 9. Sichtbare Ausführung

Alle Installationen, Downloads, Updates, Startvorgänge und Tests müssen nachvollziehbar sein.

Erstelle funktionierende Start-, Stopp-, Update- und Diagnose-Skripte für das tatsächlich verwendete Betriebssystem.

Keine versteckten Installationsprozesse.

Keine unnötigen Hintergrundprozesse.

## 10. Fertigstellung

Das Projekt ist erst fertig, wenn:

- die Studio-Anwendung startbar ist
- die ComfyUI-Verbindung funktioniert
- Referenzen verwaltet werden können
- Szenen erstellt werden können
- echte Multi-Reference-Generierungen funktionieren
- Ergebnisse gespeichert und versioniert werden
- Quality Control funktioniert
- Korrekturvorschläge bestätigt werden können
- beide Ausgabeformate unterstützt werden
- Produktionsprojekte angebunden werden können
- die Anwendung dokumentiert und reproduzierbar startbar ist

Präsentiere zum Abschluss einen vollständigen Projektbericht mit den tatsächlich implementierten Funktionen, Testergebnissen und noch bestehenden Einschränkungen.

## 11. Oberstes Ziel

Baue ein funktionierendes NO0BZ Reference Studio und nicht nur einen technischen Prototyp oder ein hübsches Dashboard.

Priorität:

1. Funktionalität
2. Referenztreue
3. Stabilität
4. Benutzerfreundlichkeit
5. Erweiterbarkeit
6. Geschwindigkeit

Beginne mit Phase 1 und arbeite anschließend selbstständig durch sämtliche Entwicklungsphasen.

Warte nicht auf eine erneute Aufforderung nach jeder Phase.

Frage nur dann nach, wenn eine Entscheidung tatsächlich Benutzerwissen oder eine kritische Freigabe benötigt.
