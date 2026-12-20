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

Die Makros liegen nach Funktion getrennt: `rhythmark.ly` enthält `\ternaer`,
`scoop.ly` die Standard-Scoop-Notation und `scoop-monti.ly` die spezielle
Kurvenform `\scoopMonti`. Manuelle Stück-Sammeldateien unter `+lilypond/`
binden die jeweils benötigten Includes relativ zu ihrem Stückordner ein;
beim Monti-Stück wird daher ausdrücklich `\scoopMonti` verwendet.

Das Skript:

1. aktiviert `venv/bin/activate`;
2. startet `python3 +source/voicegen.py --input-json "$jsonfile"`;
3. liest dieselbe JSON-Datei für die Auswahl der zu kompilierenden Stimmen;
4. kompiliert erzeugte `.lytex`-Dateien mit `lilypond-book --pdf` und
   `pdflatex`;
5. entfernt Teile der erzeugten Zwischenablage in `+voices/`.

Vor dem Parsen der ausgewählten Stückordner wendet `voicegen.py` registrierte
Bereinigungsprofile aus [+source/lilypond_cleaner.py](../+source/lilypond_cleaner.py)
an. Die Profile arbeiten nur auf den ausgewählten Ordnern und laufen vor
`parse_lilypond_assignments`.

Das Profil `Haydn_Introduktion` normalisiert die fünf Stimmen nach dem
Haendel-Schema. Zum Beispiel wird `Introduktion_eins.ly` zu
`Introduktion_Eins.ly`; `IntroduktionEins = \new Voice ... { ... }` wird zu
`IntroduktionEinsInstrumental = { \new Voice ... { ... } }`. Bereits
vorhandene Zuweisungen mit `Instrumental` oder `Vocal` werden nicht erneut
umbenannt. Die Sammeldatei `Introduktion.ly` muss die normalisierten
Dateinamen ebenfalls referenzieren.

Für ein weiteres Sonderformat:

1. Eine Bereinigungsfunktion in `lilypond_cleaner.py` ergänzen. Sie erhält den
   Stückordner als `Path` und gibt die geänderten Dateipfade zurück.
2. Die Funktion in `CLEANUP_PROFILES` unter dem exakten Ordnernamen
   registrieren. Nicht registrierte Ordner bleiben unverändert.
3. Einen Test mit einem temporären Stückordner ergänzen. Dabei auch
   Wiederholbarkeit und schon standardisierte Quellen prüfen.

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

`generate.sh` enthält relative `rm`-Befehle und ignoriert deren Fehlerausgaben.
Es entfernt generierte Unterordner und einige Zwischenformate unter
`+voices/`; `.lytex` wird inzwischen absichtlich nicht mehr mit der
Dateiendungs-Löschung entfernt. Vor Änderungen an diesem Cleanup prüfen,
welche Dateien darunter aktuell liegen. Skript nicht aus einem anderen
Arbeitsverzeichnis starten.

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

`omr.sh` ruft `+source/omr_to_lilypond.py` mit einem fest eingetragenen
Scan-Namen auf. Das Python-Skript erwartet zwei Argumente: Scan-Verzeichnis
und Dateiname. Es sucht eine `.mxl`-Datei mit demselben Basisnamen, ruft
`musicxml2ly` auf und verschiebt anschließend die erzeugte `.ly`-Datei nach
`+lilypond/<Komponist>_<Titel>/`; dafür fragt es interaktiv nach Metadaten.

Der Audiveris-Aufruf ist im Skript derzeit auskommentiert. Ein `.png` oder
`.pdf` wird somit nicht automatisch in MusicXML umgewandelt; für den
beschriebenen Pfad muss die passende `.mxl` bereits vorliegen. Zusätzlich
benötigt der aktive Konvertierungsschritt `musicxml2ly`.

Die Gradio-Oberfläche lässt sich über `python3 +source/gradio_app.py` starten,
ist aber experimentell. Ihr Upload-/Dateipfad passt derzeit nicht zuverlässig
zum oben beschriebenen `.mxl`-Ablauf; siehe [bekannte Grenzen](maintenance.md).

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
