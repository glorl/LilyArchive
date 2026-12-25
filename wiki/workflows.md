# Arbeitsabläufe und Werkzeuge

## Stimmenbücher generieren

Der zentrale Lauf ist für das Repository-Root vorgesehen:

```bash
cd /pfad/zu/LilyArchive
bash generate.sh
```

Standardmäßig wird `+voices/input.json` verwendet. Eine andere Konfiguration
kann als erstes Argument gewählt werden:

```bash
bash generate.sh input_jazz.json
# Alternativ einen Pfad angeben:
bash generate.sh +voices/input_jazz.json
```

`generate.sh` löst die Auswahl einmal in `jsonfile` auf und übergibt denselben
Pfad an `voicegen.py` sowie an die nachfolgenden `jq`-Aufrufe. So werden
Stimmen-/Stückauswahl für Generierung und Kompilierung nicht aus verschiedenen
JSON-Dateien gelesen.

Die gemeinsamen LilyPond-Dateien unter `+includes/*.ly` werden automatisch
vor jedem generierten `\book` eingebunden. Für einen neuen Include genügt
eine weitere `.ly`-Datei in `+includes/`; die Dateinamen-Reihenfolge ist
alphabetisch.

Die Makros liegen nach Funktion getrennt: `breaks.ly` enthält Breaks,
`rhythmark.ly` rhythmische Funktionen wie `\ternaer`, `dynamics.ly`
Dynamikmarkierungen, `tempo-markups.ly` Tempo- und Bewegungsmarkierungen und
`expressive-markups.ly` sonstige Ausdrucksmarkierungen. `scoop.ly` enthält die
Standard-Scoop-Notation und `scoop-monti.ly` die spezielle Kurvenform
`\scoopMonti`. Manuelle Stück-Sammeldateien unter `+lilypond/` binden die
jeweils benötigten Includes relativ zu ihrem Stückordner ein; beim Monti-Stück
wird daher ausdrücklich `\scoopMonti` verwendet.

Das Skript:

1. aktiviert `venv/bin/activate`;
2. startet `python3 +source/voicegen.py --input-json "$jsonfile"`;
3. liest dieselbe JSON-Datei für die Auswahl der zu kompilierenden Stimmen;
4. kompiliert erzeugte `.lytex`-Dateien mit `lilypond-book --pdf` und
   `pdflatex`; bei einem Fehler zeigt es die Compiler-Ausgabe und beendet den
   Lauf mit Fehlerstatus. `pdflatex` wird nach einem fehlgeschlagenen
   `lilypond-book` nicht gestartet;
5. entfernt nach erfolgreicher Kompilierung Teile der erzeugten Zwischenablage
   in `+voices/`.

Vor dem Parsen bereinigt `voicegen.py` nur die ausgewählten Stückordner mit
[+source/lilypond_cleaner.py](../+source/lilypond_cleaner.py). Neben
registrierten Einzelprofilen erkennt der Cleaner automatisch vollständige
Fremdformate mit eingebettetem `\paper`, `\layout` und `\bookpart`: Er behält
die in den Bookparts verwendeten Musikzuweisungen, benennt sie nach
`<Stück><Stimme><part>` und entfernt den fremden Seiten-/Book-Aufbau sowie
lokale Formatdirektiven. Wiederverwendbare lokale Befehlsdefinitionen werden
aus den Stimmen herausgenommen und nach ihrer Funktion in die passenden
Dateien unter `+includes/` übernommen. Die ursprüngliche `\language`-Angabe
bleibt für die Noten erhalten. Die Partnamen werden aus den Variablennamen
abgeleitet und bei fehlenden Datenbankeinträgen zur Bestätigung angeboten.

Die Ablageregeln für neu erkannte Definitionen sind fest im Cleaner
hinterlegt:

| Kategorie | Erkennung | Zieldatei |
|---|---|---|
| Breaks | `\break`, `\pageBreak` | `breaks.ly` |
| Rhythmus | `define-music-function`, `\tuplet`, `\acciaccatura`, `\ternaer` | `rhythmark.ly` |
| Dynamik | `\dynamic` oder Begriffe wie `cresc`, `dim`, `ffz`, `smorz` | `dynamics.ly` |
| Tempo | Begriffe wie `rit`, `rall`, `accel`, `string`, `tempo`, `mosso` | `tempo-markups.ly` |
| Ausdruck | übrige `\markup`-Definitionen, etwa `solo` und `sec.` | `expressive-markups.ly` |
| Scoop-Notation | `\scoop` und die zugehörige Scheme-Funktion | `scoop.ly` |
| Monti-Scoop | `\scoopMonti` und die zugehörige Scheme-Funktion | `scoop-monti.ly` |

Die Regeln werden in dieser Reihenfolge angewendet. Wird eine verwendete
lokale Definition nicht erkannt, bricht die Bereinigung mit dem Befehlsnamen
und dem Hinweis auf die Klassifizierungsregeln ab, statt sie still zu
entfernen. Eine gleichnamige, abweichende Definition im Zieldatei-Modul führt
ebenfalls zu einem Fehler. Identische Definitionen werden nicht dupliziert;
neue Definitionen werden deterministisch nach Namen angehängt. Neue
Befehlstypen sollen durch eine passende Klassifizierungsregel und einen Test
ergänzt werden. Es gibt absichtlich keine Sammel-Include-Datei, weil
`voicegen.py` alle direkten Include-Dateien ohnehin automatisch einbindet.
Die drei registrierten Befehle `\ternaer`, `\scoop` und `\scoopMonti` werden
bei Aufrufen ausdrücklich erkannt. Der Cleaner prüft, dass der zugehörige
Include den Befehl und – bei den Scoops – auch dessen Scheme-Implementierung
enthält. Bei Fremdformaten sind diese gemeinsamen Includes maßgeblich; lokale
Scoop-Definitionen werden nicht als unvollständige Kopie in andere Module
verschoben.

Die älteren Makros aus dem Weihnachtsoratorium wurden nach denselben Regeln
eingeordnet: Breaks nach `breaks.ly`, Dynamikmarkierungen nach
`dynamics.ly`, Tempobegriffe wie `stringendo`, `rit` und `accel` nach
`tempo-markups.ly`; `solo` und `sec.` sind Ausdrucksmarkierungen und liegen
in `expressive-markups.ly`. `sec.` wird nicht als Tempowechsel behandelt.
`mBreak` wird in den Bach-, Elgar- und Mussorgsky-Quellen aufgerufen;
`\solo` kommt im Mussorgsky-Material vor. Der Include-Integrationstest
kompiliert diese Aufrufe zusammen mit repräsentativen Break-, Dynamik-,
Tempo- und Ausdrucksmarkierungen. Die übrigen älteren Befehle sind derzeit
Definitionen zur Wiederverwendung; ihr Einlesen und ihre Zuordnung wird
zusätzlich direkt getestet.

Im alten Bach-File ist `mBreak` allerdings leer definiert, obwohl es dort
häufig aufgerufen wird. Der Cleaner entfernt in diesem Fall sowohl die leere
Definition als auch ihre Aufrufe, statt sie in den aktiven `\break`-Befehl
umzuwandeln. So bleibt das bisherige Layout unverändert.

Die Bezeichnung einer Zuweisung folgt `<Stück><Stimme><part>`. Der Stückname
kommt aus dem Dateinamen vor dem letzten Unterstrich, die Stimme aus dem
Dateinamen danach. Der optionale dritte Bestandteil kommt aus `parts` in
`pieces.sqlite`; ist `parts` leer, bleibt auch der dritte Bestandteil leer.
Damit lautet Haydns Bezeichnung `IntroduktionEins`, nicht
`IntroduktionEinsInstrumental`. Bei Händels Ombra mai fu liefert `parts` die
Werte `Instrumental` und `Vocal`, also zum Beispiel
`OmbraMaiFuEinsInstrumental`.
Ein historischer `parts`-Wert, der exakt dem Stücknamen entspricht, wird als
redundante Wiederholung und nicht als dritter Bestandteil behandelt.

Das Profil `Haydn_Introduktion` normalisiert außerdem die Schreibweise der
Dateinamen (`Introduktion_eins.ly` → `Introduktion_Eins.ly`) und setzt eine
äußere geschweifte Klammer um den Wert der Zuweisung. Die Sammeldatei
`Introduktion.ly` muss die normalisierten Dateinamen ebenfalls referenzieren.

Ein vollständiger Datenbankeintrag wird ohne Nachfrage übernommen. Nur wenn
ein Eintrag oder erforderliche Angaben fehlen, fragt der Bereiniger gezielt
die fehlenden Werte ab und speichert sie. Vorhandene vollständige Werte
korrigiert man direkt in `pieces.sqlite`. Erforderlich sind `foldername`,
`title`, `composer`, `instrumentname`, `padding`, `basicdistance` und
`piece_type`; `parts_long` ist erforderlich, sobald `parts` Einträge enthält.
`subtitle` ist optional und wird bei Fehlen nicht abgefragt. `parts` darf leer
sein, wenn die Zuweisungen eindeutig zu einem Stück gehören. Bei einem neuen
Eintrag werden verfügbare Part-Suffixe vorgeschlagen; Listen können
kommasepariert eingegeben werden, `-` steht für keine Parts.

Ist `parts` leer, aber der Ordner enthält mehrere Stückpräfixe oder eine
Zuweisung passt nicht zum Datei-Stück und zur Stimme, bricht der Bereiniger
mit einer erklärenden Fehlermeldung ab. Nicht-interaktive Läufe brechen
ebenfalls ab, wenn Pflichtmetadaten fehlen oder keine Stimmen-Dateien erkannt
werden.

Für ein weiteres Sonderformat:

1. Dateien nach dem Muster `<Stück>_<Stimme>.ly` in einen Stückordner legen
   und den Ordner in der `input*.json` auswählen. Unterstützte Stimmen sind in
   `VOICE_FILENAMES` festgelegt.
2. Bei einem fehlenden Datenbankeintrag die interaktiven Metadatenfragen
   beantworten und die vorgeschlagenen Parts bestätigen oder korrigieren.
   Der Bereiniger schreibt die standardisierten Zuweisungen und Metadaten.
3. Für abweichende Formate, die nicht automatisch als vollständiges
   Fremdformat erkannt werden, eine Bereinigungsfunktion in
   `lilypond_cleaner.py` ergänzen und in `CLEANUP_PROFILES` registrieren.
   Dazu einen Test mit temporären Quellen, Wiederholbarkeit und bereits
   standardisierten Dateien ergänzen.

Der Parser in `lilyfunctions.py` verarbeitet ausschließlich direkte,
reguläre `*.ly`-Dateien des Stückordners. Unterordner wie `Handschriftl/` und
deren Notizen werden ignoriert, nicht gelöscht oder geöffnet. Ein einfacher,
nicht als JSON codierter `parts`-Wert aus der Datenbank wird vom Generator als
ein einzelner Listeneintrag behandelt.

Voraussetzungen, die der aktuelle Lauf verwendet: Python mit `pandas`,
LilyPond inklusive `lilypond-book`, `pdflatex` und `jq`. Das Repository
enthält keine `requirements.txt`, `pyproject.toml` oder vergleichbare
Dependency-Definition. Eine vorhandene lokale virtuelle Umgebung ist daher
nicht automatisch reproduzierbar.

Wenn nur `.lytex`-Dateien erzeugt werden sollen, kann `voicegen.py` separat
vom Repository-Root gestartet werden. Dabei ist die Konfigurationsdatei
erforderlich:

```bash
python3 +source/voicegen.py --input-json +voices/input.json
```

Die Datenbank `+voices/pieces.sqlite` bleibt unabhängig von der JSON-Auswahl.

### Vorsicht bei Bereinigung

`generate.sh` enthält relative `rm`-Befehle, deren Fehlerausgaben ignoriert
werden. Compilerfehler werden dagegen angezeigt und brechen den Lauf ab. Das
Skript entfernt nach erfolgreicher Kompilierung generierte Unterordner und
einige Zwischenformate unter `+voices/`; `.lytex` wird inzwischen absichtlich
nicht mehr mit der Dateiendungs-Löschung entfernt. Vor Änderungen an diesem
Cleanup prüfen, welche Dateien darunter aktuell liegen. Skript nicht aus einem
anderen Arbeitsverzeichnis starten.

## Manuelle Stückkompilierung

Viele Skripte in `+idea_collection/` und einige Stückordner unter
`+lilypond/` kompilieren ein einzelnes Stück oder eine Stimme. Sie verwenden
relative Dateinamen, also zuerst in den jeweiligen Ordner wechseln und dort
das passende Skript starten, zum Beispiel:

```bash
cd '+idea_collection/05_Bass'
bash compile_bass.sh
```

Die Namen und Schritte unterscheiden sich je Ordner. Häufig rufen die
Skripte `lilypond-book` und `pdflatex` auf. Mehrere löschen vorab mit
`rm -r */` Unterordner und `.tex`-Dateien. Immer erst den Inhalt des
Arbeitsordners und `git status` prüfen.

## OMR-Prototyp

Die Strukturierung bestehender Bach- oder Mussorgsky-Quelldateien durch
`lilypond_cleaner.py` ist unabhängig von OMR. Für neue Scans ruft der
Konverter Audiveris im Batchmodus auf und übergibt den MusicXML-Export danach
an `musicxml2ly`. Vorhandene MusicXML-Dateien durchlaufen Audiveris nicht.

Unterstützte Eingaben sind `.mxl`, `.musicxml`, `.xml`, `.bmp`, `.jpg`,
`.jpeg`, `.png`, `.tif`, `.tiff` und `.pdf`. Audiveris und LilyPond müssen
separat installiert sein; Audiveris muss als `audiveris` im `PATH` verfügbar
sein. Audiveris-Zwischendateien werden temporär verarbeitet und danach
entfernt. Eine Mehrfachausgabe wird als Fehler gemeldet, statt willkürlich
eine Partitur auszuwählen.

`omr.sh` ist ein Wrapper für das Python-Skript:

```bash
bash omr.sh Scan score.tif --no-move
```

Das Python-Skript erwartet Eingabeverzeichnis und Dateiname.
Optional können `--composer`, `--title` und `--voice` übergeben werden.
Ohne `--no-move` fragt es interaktive Metadaten ab, erzeugt
`+lilypond/<Komponist>_<Titel>/` und verschiebt die `.ly`-Datei dorthin.
Mit `--no-move` bleibt die Datei neben der Eingabe.

Die Gradio-Oberfläche lässt sich über `python3 +source/gradio_app.py`
starten und akzeptiert dieselben Bild-, PDF- und MusicXML-Dateien. Sie läuft
standardmäßig im `--no-move`-Modus, entfernt die Upload-Zwischendatei nach
dem Lauf und gibt die erzeugte LilyPond-Datei unter `omr_output/` zurück.
Audiveris wird separat aufgerufen und nicht in LilyArchive gebündelt. Laut
offizieller [Release-Seite](https://github.com/Audiveris/audiveris/releases)
ist 5.11.0 derzeit die neueste veröffentlichte Version. Audiveris steht unter
AGPL-3.0; vor einer Weitergabe eines Gesamtpakets die Lizenzfolgen prüfen.

## Git und generierte Dateien

`.gitignore` schließt unter anderem PDFs, MIDI-Dateien, MusicXML-Dateien,
OMR-Dateien, `venv/`, `Scan/*` und die meisten
`+lilypond/*/*.lytex`-Dateien aus. Andere Compiler-Ausgaben wie `.eps`, `.tex`,
`.log` oder LilyPond-Snippets können sichtbar und untracked bleiben.

Vor einem Commit deshalb gezielt prüfen:

```bash
git status --short
git diff --check
```

Nur beabsichtigte Quell- und Metadatenänderungen stagen, nicht pauschal alle
Build-Ausgaben übernehmen.

## Include-Integrationstest

Der [Test `tests/test_voicegen_includes.py`](../tests/test_voicegen_includes.py) erzeugt in einem temporären
Arbeitsverzeichnis die Eins-Stimme für `Patscheck_Ellington` und
`Patscheck_GlennMillerStory`. Er nutzt die vorhandenen Stückmetadaten und
Stimmenkonfiguration, ergänzt dort nur testweise die beiden Ordner, prüft die
automatischen Includes und kompiliert das erzeugte Buch mit LilyPond und
LaTeX:

```bash
PYTHONDONTWRITEBYTECODE=1 venv/bin/python -m unittest discover -s tests -v
```

Die Testgenerierung schreibt nicht in die produktiven `+voices/`- oder
`+lilypond/`-Ordner.
