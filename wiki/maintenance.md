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

- Der OMR-Workflow akzeptiert MusicXML direkt oder schickt Bild-/PDF-Eingaben
  an Audiveris (`-batch -export -output`) und danach den Export an
  `musicxml2ly`. Audiveris und LilyPond sind externe Voraussetzungen.
- `omr.sh` und `gradio_app.py` verwenden denselben Konverter, aber die
  Weboberfläche bleibt mit `--no-move` im Arbeitsordner `omr_output`.
- Audiveris ist nicht im Repository enthalten und lokal aktuell nicht
  installiert; der Bildimport lässt sich daher hier noch nicht mit echten
  Scans Ende-zu-Ende ausführen.
- Die Konvertierung führt keine garantierte Erkennung oder Korrektur von
  Dynamikzeichen, Notensystemen, Transpositionen, Text oder Akkoladen durch.
  Das Ergebnis muss vor der Übernahme in Stückordner, Metadaten und Stimmen
  geprüft werden.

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
