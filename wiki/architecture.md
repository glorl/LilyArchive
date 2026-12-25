# Architektur und Verzeichnisübersicht

## Hauptbereiche

### `+lilypond/` – Stückquellen

Jedes Stück liegt typischerweise in einem eigenen Ordner, zum Beispiel
`+lilypond/Abreu_TicoTico/`. Dort liegen die `.ly`-Quelldateien. Häufig gibt
es eine Hauptdatei sowie Stimmen-Dateien mit Namen wie `_Eins`, `_Zwei`,
`_Drei`, `_Vier` oder `_Bass`. Die Namensbestandteile sind relevant für die
automatische Zuordnung durch `voicegen.py`.

Der Generator schreibt auch Bookpart-`.lytex`-Dateien in diese Stückordner.
Diese Dateien sind im Allgemeinen von Git ausgeschlossen; die Ausnahme für
`+lilypond/PKZ_Liedersammlung/*.lytex` ist in `.gitignore` ausdrücklich
konfiguriert.

### `+idea_collection/` – Arbeits- und Repertoireordner

Enthält eine große Sammlung älterer oder manuell organisierter Stücke,
Stimmen, Übungsmaterial und Kompilierungsskripte. Unterordner wie `00_Partitur`,
`01_Kl1` bis `05_Bass` gruppieren Material nach Instrument/Stimme; andere
Ordner gruppieren einzelne Stücke. Die Skripte in diesen Ordnern sind
stückspezifisch und nicht durch einen zentralen Build vereinheitlicht.

### `+source/` – Python-Werkzeuge

- `voicegen.py`: liest JSON-Konfiguration und SQLite-Metadaten, sucht
  LilyPond-Zuweisungen und erzeugt Bookpart-/Buchdateien.
- `lilyfunctions.py`: Hilfsfunktionen zum Extrahieren von Zuweisungen,
  Ersetzen von Vorlagen-Platzhaltern, Filtern und Stimmen-Zählen.
- `omr_to_lilypond.py`: experimenteller Importpfad von Bild/PDF über
  Audiveris-MusicXML oder direkt von MusicXML zu LilyPond.
- `gradio_app.py`: Gradio-Oberfläche für denselben OMR-Prototyp.

### `+voices/` und `+templates/` – Metadaten, Konfiguration und Ausgabe

`+voices/` enthält versionierte Eingaben (`input*.json`, `pieces.sqlite`)
sowie generierte Bücher und Compiler-Ausgaben. `+templates/` enthält die
Vorlagen, aus denen `voicegen.py` LaTeX/LilyPond-Dateien zusammensetzt.

`generate.sh` verwendet standardmäßig `input.json`; ein alternatives JSON kann
als erstes Argument übergeben werden. Der aufgelöste Pfad wird sowohl an
`voicegen.py` als auch an die Stimmenauswahl für die Kompilierung
weitergereicht. Die Datenbank bleibt `pieces.sqlite`. Das Skript kompiliert
anschließend konfigurierte Stimmen; Compiler-Ausgaben bleiben sichtbar und
Kompilierfehler beenden den Lauf, bevor `pdflatex` beziehungsweise die
abschließende Bereinigung ausgeführt wird. Nach erfolgreicher Kompilierung
räumt das Skript einen Teil der Zwischendateien in `+voices/` auf.

### Weitere Bereiche

- `+includes/`: gemeinsam genutzte LilyPond-Makros, thematisch in
  `breaks.ly`, `rhythmark.ly`, `dynamics.ly`, `tempo-markups.ly` und
  `expressive-markups.ly` gegliedert. `scoop.ly` enthält die Standard-Scoop-
  Notation und `scoop-monti.ly` die abweichende Monti-Variante `\scoopMonti`.
  `voicegen.py` fügt alle direkten `*.ly`-Dateien aus diesem Ordner sortiert
  vor dem `\book` in jedes generierte Stimmenbuch ein. Der Cleaner ordnet
  erkannte lokale Befehle nach festen Regeln diesen Modulen zu; Regeln,
  Konfliktverhalten und Erweiterungshinweise stehen in
  [Arbeitsabläufe und Werkzeuge](workflows.md). Manuelle Stückkompilierungen
  binden die jeweils benötigten Makrodateien direkt ein.
- `Scan/`: lokale Scan-/OMR-Arbeitsdateien. `Scan/*` ist in `.gitignore`
  ausgeschlossen.
- `makesql.py`: kleine SQLite-Schemamigration; keine vollständige
  Datenbank-Erstellung oder -Befüllung.
- `omr.sh`: Kommandozeilen-Wrapper für Bild-/MusicXML-Konvertierungen.

## Generierungsfluss

```text
generate.sh: jsonfile ──┐
+voices/<jsonfile> ──────┴─> +source/voicegen.py ─> .lytex-Dateien
+voices/pieces.sqlite ───┐                            │
+lilypond/<Stück>/*.ly ──┼────────────────────────────┤
+templates/*.lytex ──────┘                            │
                              lilypond-book + pdflatex <┘
                                      │
                                      └─> PDF/Compiler-Artefakte in +voices/
```

Der Generator setzt voraus, dass er vom Repository-Root gestartet wird. Die
manuellen Stückskripte haben dagegen meist das Stückverzeichnis als
Arbeitsverzeichnis.

## Namenskonvention und Extraktion

Der Generator sucht in den Stückordnern nach LilyPond-Zuweisungen wie
`Name = { ... }`. Er gleicht Namen mit dem Stück-Teil (`parts`) und dem
Stimmennamen aus der Konfiguration ab. Daher können Änderungen an
Datei-/Zuweisungsnamen beeinflussen, ob eine Stimme im generierten Buch
erscheint. Details und Metadatenfelder stehen in
[Datenmodell und Eingabedateien](data-model.md).
