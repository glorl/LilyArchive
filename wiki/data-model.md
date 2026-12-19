# Datenmodell und Eingabedateien

## JSON-Konfiguration

`+source/voicegen.py` erhält die Konfigurationsdatei über das erforderliche
Argument `--input-json`. `generate.sh` wählt sie über sein erstes Argument
aus; ohne Argument ist `+voices/input.json` der Standard. Zum Beispiel:

```bash
bash generate.sh input_jazz.json
```

Der ausgewählte Pfad wird von `generate.sh` sowohl an `voicegen.py` als auch
an `jq` weitergegeben. Ein bloßer Dateiname wird relativ zu `+voices/`
aufgelöst; Pfade (relativ oder absolut) werden direkt verwendet. Die
JSON-Datei enthält zum Beispiel:

```json
{
  "Stuecke": {
    "voices": ["Eins", "Bass"],
    "folders": ["Abreu_TicoTico", "Berlin_WhiteChristmas"]
  }
}
```

- `voices`: Stimmen, die erzeugt werden sollen. Ein Eintrag kann auch eine
  Liste von Stimmen sein; diese wird als kombinierte Partitur (`Partitur`)
  behandelt.
- `folders`: Ordnernamen unter `+lilypond/`, die verarbeitet werden.

[`+voices/input.json`](../+voices/input.json) und
[`+voices/input_jazz.json`](../+voices/input_jazz.json) sind Konfigurationen,
die auf dieselbe Weise ausgewählt werden können. `voicegen.py` enthält keinen
fest eingestellten Dateinamen.

## SQLite-Datenbank

Die versionierte Datenbank `+voices/pieces.sqlite` enthält eine Tabelle
`pieces`. Die Generatorlogik erwartet mindestens diese Spalten:

| Feld | Verwendung |
| --- | --- |
| `foldername` | Name des Unterordners in `+lilypond/`. |
| `title`, `subtitle`, `composer` | Beschriftung der Stücke im Bookpart. |
| `parts`, `parts_long` | JSON-kodierte Listen der Teile/Anzeigenamen. |
| `instrumentname` | JSON-kodierte Instrumentnamen je Stimme. |
| `padding`, `basicdistance` | JSON-kodierte LilyPond-Abstandswerte je Stimme. |
| `piece_type` | Typ; Standardwert ist `bookpart`. Es gibt auch Codepfade für `songsheet`. |

Mehrere Felder sind JSON-Text innerhalb der SQLite-Spalte, nicht native
SQLite-Arrays. `makesql.py` fügt bei Bedarf nur `padding` und `basicdistance`
hinzu. Das Skript befüllt die Datenbank nicht.

Beim Verarbeiten eines Stücks sucht der Generator dessen Datenbankzeile und
liest daraus Metadaten. Fehlende Zeilen, fehlende Stimmenschlüssel oder
ungültige JSON-Werte führen voraussichtlich zu Laufzeitfehlern; es gibt keinen
vollständigen Validierungsschritt vor der Generierung.

## LilyPond-Quelldateien

Der Parser in `lilyfunctions.py` scannt Dateien im Stückordner nach
geschweiften Blöcken, die wie LilyPond-Zuweisungen aussehen. Beim Matching
werden Stückteil und Stimme im Zuweisungsnamen gesucht. Eine konsistente
Namensgebung der Zuweisungen und die in der Datenbank konfigurierten
`parts` sind deshalb wichtig.

Der Parser ist ein einfacher Textscanner und kein LilyPond-Parser. Er
berücksichtigt LilyPond-Kommentare, Strings und die vollständige Grammatik
nicht zuverlässig. Vermeide deshalb, ihn als allgemeine LilyPond-Analyse zu
behandeln. Außerdem versucht er derzeit, jeden direkten Eintrag im
Stückordner als UTF-8-Text zu öffnen, nicht nur `.ly`-Dateien. Verzeichnisse
oder Binärdateien im Stückordner können die Verarbeitung deshalb abbrechen.
Wenn vor dem nächsten `{` eine neue Zuweisung beginnt, verwirft der Parser
den vorherigen Ausdruck ohne Block und setzt bei der neuen Zuweisung fort.
Das ist wichtig für Befehle wie `scoop = \once ...`, die vor einer
Notenzuweisung stehen, aber selbst keinen `{ ... }`-Block enthalten.

## Ausgabe

`voicegen.py` erzeugt pro Stück Bookpart-`.lytex`-Dateien und pro Stimme ein
Buch-`.lytex` in `+voices/`. `generate.sh` versucht dann, diese Dateien mit
`lilypond-book --pdf` und `pdflatex` zu kompilieren. Der Songbook-Pfad ist
teilweise vorhanden, aber in `generate.sh` derzeit auskommentiert.
