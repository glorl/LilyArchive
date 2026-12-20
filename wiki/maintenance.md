# Bekannte Grenzen und Hinweise für Änderungen

Diese Seite hält beobachtetes Verhalten des aktuellen Codes fest. Sie ist
keine Aussage, dass alle genannten Bereiche bereits produktionsreif oder
vollständig getestet sind.

## Generierung

- `generate.sh` setzt eine lokale `venv/` voraus und startet am besten vom
  Repository-Root. Es verwendet standardmäßig `input.json`; eine alternative
  JSON-Datei lässt sich als erstes Argument übergeben, z. B.
  `bash generate.sh input_jazz.json`.
- `generate.sh` prüft die Stimmenerzeugung sowie die Rückgabewerte von
  `lilypond-book` und `pdflatex`. Compiler-Ausgaben bleiben sichtbar und ein
  Fehler beendet den Lauf; `pdflatex` wird nach einem fehlgeschlagenen
  `lilypond-book` nicht gestartet. Die abschließenden relativen `rm`-Befehle
  unterdrücken weiterhin ihre Fehlerausgaben.
- Die Bereinigung in `generate.sh` und mehreren Stückskripten löscht relative
  Unterordner bzw. Zwischenformate. Vor einem Lauf Arbeitsverzeichnis und
  ungesicherte Ausgaben prüfen.
- Die Bookpart-Generierung setzt passende Datenbankmetadaten voraus. Für
  registrierte Stückordner fragt der Bereiniger fehlende Metadaten interaktiv
  ab und speichert sie; nicht-interaktive Läufe brechen bei fehlenden
  Einträgen ab.
- `voicegen.py` hat einen partiellen `songsheet`-Pfad; dessen `songsheet`
  Hilfsklasse ist ein unvollständiger Entwurf. Die Songbook-Kompilierung in
  `generate.sh` ist auskommentiert.

## OMR und Weboberfläche

- In `omr_to_lilypond.py` ist der Audiveris-Aufruf auskommentiert; die aktive
  Konvertierung ruft `musicxml2ly` auf einer vorhandenen `.mxl` auf.
- `omr.sh` enthält einen fest codierten Beispiel-Dateinamen und muss für einen
  anderen Scan angepasst werden.
- `gradio_app.py` ist nicht deckungsgleich mit dem Konvertierungsskript:
  Die Oberfläche wird als PNG-Upload beschriftet, während das Skript eine
  vorhandene `.mxl` benötigt. Außerdem verschiebt das Konvertierungsskript
  die `.ly`-Datei nach `+lilypond/`, während die Oberfläche sie anschließend
  in ihrem Arbeitsordner sucht. Änderungen an diesem Ablauf sollten beide
  Seiten gemeinsam berücksichtigen.

## Portabilität und Abhängigkeiten

- Im Repository wurde keine Dependency- oder Build-Manifestdatei gefunden.
  Python-Pakete und externe Programme sind daher nicht vollständig
  dokumentiert oder automatisiert installierbar.
- Einzelne LilyPond-Dateien/Vorlagen enthalten lokale absolute Pfade. Vor
  Verwendung auf einem anderen Rechner diese Stellen kontrollieren.
- Die Schreibweise mit `+` in Verzeichnisnamen muss in Shell-Befehlen
  geschützt/gequotet werden.

## Tests

Es wurde keine zentrale Testkonfiguration oder automatisierte Testsuite
gefunden. Für Änderungen am Generator sind mindestens gezielte Prüfungen der
betroffenen JSON-/Datenbankeingaben sowie ein Lauf mit den benötigten lokalen
Werkzeugen sinnvoll. OMR-Änderungen sollten mit einer bekannten `.mxl` und
einem temporären Zielordner getestet werden, damit bestehende Musikdaten
unangetastet bleiben.
