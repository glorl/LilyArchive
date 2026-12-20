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
| `parts`, `parts_long` | Teile und Anzeigenamen. Üblicherweise JSON-kodierte Listen; einfache Einzelwerte werden als ein Element behandelt. `parts` liefert den optionalen dritten Bestandteil des Zuweisungsnamens. |
| `instrumentname` | JSON-kodierte Instrumentnamen je Stimme. |
| `padding`, `basicdistance` | JSON-kodierte LilyPond-Abstandswerte je Stimme. |
| `piece_type` | Typ; Standardwert ist `bookpart`. Es gibt auch Codepfade für `songsheet`. |

Mehrere Felder sind JSON-Text innerhalb der SQLite-Spalte, nicht native
SQLite-Arrays. `makesql.py` fügt bei Bedarf nur `padding` und `basicdistance`
hinzu. Das Skript befüllt die Datenbank nicht.

Vor dem Parsen führt `voicegen.py` den Bereiniger für ausgewählte
Stückordner aus. Er liest `parts` aus der passenden Datenbankzeile und benennt
Zuweisungen nach `<Stück><Stimme><part>`. Der Stückname und die Stimme stammen
aus Dateiname und Stimmen-Suffix; bei leerem `parts` wird kein dritter
Bestandteil angefügt. So wird Haydns `IntroduktionEinsInstrumental` zu
`IntroduktionEins`, während bei Händel `Instrumental` oder `Vocal` als Part
erhalten bleibt. Ein historischer Partname, der exakt dem Stücknamen
entspricht, wird nicht doppelt angefügt.

Vollständige Fremdscore-Dateien mit `\paper`, `\layout` und `\bookpart` werden
automatisch erkannt. Der Cleaner übernimmt daraus die in den Bookparts
referenzierten Musikzuweisungen, leitet Partnamen aus den Variablennamen ab
und entfernt den eingebetteten Seiten-/Book-Aufbau samt lokalen
Formatdirektiven. Wiederverwendbare lokale Befehle sortiert er in thematische
Dateien unter `+includes/` ein. Die Ablageregeln für Breaks, Rhythmus,
Dynamik, Tempo und Ausdruck sowie das Verhalten bei unbekannten oder
abweichenden Definitionen sind in
[Arbeitsabläufe und Werkzeuge](workflows.md) beschrieben. Die ursprüngliche
LilyPond-`language`-Angabe wird an den Musikblöcken erhalten, damit etwa
deutsche Notennamen wie `h` gültig bleiben.

Vollständige Datenbankzeilen werden ohne Rückfrage verwendet. Fehlt die Zeile
oder ein Pflichtwert, fragt der Bereiniger bei interaktiver Ausführung nur
den fehlenden Wert ab und speichert ihn; vollständige Werte werden nicht zur
Bestätigung vorgelegt. Pflichtwerte sind `foldername`, `title`,
`composer`, `instrumentname`, `padding`, `basicdistance` und `piece_type`;
`parts_long` ist nur bei nichtleeren `parts` erforderlich. `subtitle` ist
optional. Bei leerem `parts` müssen alle Zuweisungen eindeutig zu einem
Stückpräfix und einer Stimme passen; mehrere Stückpräfixe oder nicht passende
Zuweisungen erzeugen einen Fehler statt einer stillen Fehlzuordnung.
Nicht-interaktive Läufe brechen bei fehlenden Pflichtwerten ab.

## LilyPond-Quelldateien

Der Parser in `lilyfunctions.py` scannt ausschließlich direkte, reguläre
`*.ly`-Dateien im Stückordner nach geschweiften Blöcken, die wie
LilyPond-Zuweisungen aussehen. Unterordner, etwa mit Notizen, und andere
Dateitypen werden ignoriert. Beim Matching werden Part und Stimme im
Zuweisungsnamen gesucht. Eine konsistente Namensgebung der Zuweisungen und
die in der Datenbank konfigurierten `parts` sind deshalb wichtig.

Der Parser ist ein einfacher Textscanner und kein LilyPond-Parser. Er
berücksichtigt LilyPond-Kommentare, Strings und die vollständige Grammatik
nicht zuverlässig. Vermeide deshalb, ihn als allgemeine LilyPond-Analyse zu
behandeln. Wenn vor dem nächsten `{` eine neue Zuweisung beginnt, verwirft der Parser
den vorherigen Ausdruck ohne Block und setzt bei der neuen Zuweisung fort.
Das ist wichtig für Befehle wie `scoop = \once ...`, die vor einer
Notenzuweisung stehen, aber selbst keinen `{ ... }`-Block enthalten.

## Ausgabe

`voicegen.py` erzeugt pro Stück Bookpart-`.lytex`-Dateien und pro Stimme ein
Buch-`.lytex` in `+voices/`. `generate.sh` versucht dann, diese Dateien mit
`lilypond-book --pdf` und `pdflatex` zu kompilieren. Der Songbook-Pfad ist
teilweise vorhanden, aber in `generate.sh` derzeit auskommentiert.
