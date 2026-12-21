#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 2 ]]; then
  echo "Verwendung: bash omr.sh <Scan-Verzeichnis> <MXL-Datei> [--no-move]" >&2
  echo "Beispiel: bash omr.sh Scan score.mxl --no-move" >&2
  exit 2
fi

python3 +source/omr_to_lilypond.py "$@"

