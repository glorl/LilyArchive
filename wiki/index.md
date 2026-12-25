# LilyArchive Wiki

## Einstieg

Im Repository wurde keine `README.md` gefunden. Dieses Wiki ist daher der
Einstiegspunkt für Projektstruktur, Datenfluss und Arbeitsabläufe.

LilyArchive ist vor allem ein Archiv von LilyPond-Noten und Werkzeugen, um
daraus Stimmen, Partituren und Songbooks zu erzeugen. Der experimentelle
OMR-Pfad kann vorhandene MusicXML-Dateien konvertieren und Notenbilder über
Audiveris zunächst nach MusicXML erkennen.

## Kategorien

- [Architektur und Verzeichnisübersicht](architecture.md)
- [Datenmodell und Eingabedateien](data-model.md)
- [Arbeitsabläufe und Werkzeuge](workflows.md)
- [Bekannte Grenzen und Hinweise für Änderungen](maintenance.md)

## Wichtige Einstiegspunkte

| Bereich | Datei oder Ordner | Zweck |
| --- | --- | --- |
| Stimmen-/Buchgenerierung | [`generate.sh`](../generate.sh), [`+source/voicegen.py`](../+source/voicegen.py) | Erzeugt LaTeX/LilyPond-Dateien und kompiliert konfigurierte Bücher. |
| Generator-Vorlagen | [`+templates/`](../+templates) | Vorlagen für Bücher, Bookparts und Songbooks. |
| Musikdaten | [`+lilypond/`](../+lilypond) | Stückordner mit LilyPond-Quellen und Metadaten. |
| Generator-Konfiguration | [`+voices/input.json`](../+voices/input.json), [`+voices/input_jazz.json`](../+voices/input_jazz.json) | JSON-Auswahl für `generate.sh`; Standard ist `input.json`. |
| Stückdatenbank | [`+voices/pieces.sqlite`](../+voices/pieces.sqlite) | Metadaten, die der Generator den Noten zuordnet. |
| OMR-Konvertierung | [`+source/omr_to_lilypond.py`](../+source/omr_to_lilypond.py), [`omr.sh`](../omr.sh) | Experimenteller Pfad von Bild/PDF über Audiveris oder direkt von MusicXML zu LilyPond. |
| Gemeinsame LilyPond-Helfer | [`+includes/`](../+includes) | Wiederverwendbare LilyPond-Makros. |

## Arbeitsverzeichnis beachten

Die Werkzeuge verwenden überwiegend relative Pfade zum Repository-Root oder
zum jeweils aktuellen Stückordner. Vor dem Ausführen eines Skripts dessen
Arbeitsverzeichnis prüfen. Viele Dateinamen beginnen mit `+`; diese Pfade in
Shell-Befehlen immer quoten.

Generierte PDF-, LilyPond- und LaTeX-Zwischendateien können neben Quellen
liegen. Vor `git add -A` den Git-Status kontrollieren; nicht jede generierte
Datei ist ein gewünschter Quellstand.
