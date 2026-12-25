#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 2 ]]; then
  echo "Verwendung: bash omr.sh <Eingabe-Verzeichnis> <Datei> [Optionen]" >&2
  echo "Beispiel: bash omr.sh Scan score.tif --no-move" >&2
  exit 2
fi

python3 +source/omr_to_lilypond.py "$@"

