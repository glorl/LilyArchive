set -o pipefail

jsonfile="${1:-input.json}"
if [[ "$jsonfile" != /* && "$jsonfile" != */* ]]; then
    jsonfile="+voices/$jsonfile"
fi
if [[ ! -f "$jsonfile" ]]; then
    printf 'Eingabe-JSON nicht gefunden: %s\n' "$jsonfile" >&2
    exit 1
fi
jsonfile="$(realpath "$jsonfile")"

# activate virtual environment
source venv/bin/activate
# generate voice 
if ! python3 +source/voicegen.py --input-json "$jsonfile"; then
    printf 'Stimmenerzeugung fehlgeschlagen.\n' >&2
    exit 1
fi

cd +voices/ 

# Process bookparts (if voices are configured and not empty)
if ! jq -e '.Stuecke.voices | type == "array"' "$jsonfile" >/dev/null; then
    printf 'Ungültige JSON-Konfiguration: Stuecke.voices muss eine Liste sein.\n' >&2
    exit 1
fi
voicelist=$(jq -r '.Stuecke.voices[]' "$jsonfile")
if [ -n "$voicelist" ]; then
    if ! jq -c '.Stuecke.voices[]' "$jsonfile" | while IFS= read -r i; do
        if echo "$i" | jq -e 'type == "array"' > /dev/null 2>&1; then
            Voice="Partitur"
        else
            Voice=$(echo "$i" | jq -r '.')
        fi
        if [ ! -z "$Voice" ] && [ -f "${Voice}.lytex" ]; then
            echo "Verarbeite $Voice"
            if ! lilypond-book --pdf "${Voice}.lytex"; then
                printf 'Kompilierung mit lilypond-book fehlgeschlagen: %s.lytex\n' "$Voice" >&2
                exit 1
            fi
            if ! pdflatex -interaction=nonstopmode -halt-on-error "${Voice}.tex"; then
                printf 'Kompilierung mit pdflatex fehlgeschlagen: %s.tex\n' "$Voice" >&2
                exit 1
            fi
        fi
    done; then
        printf 'Stimmenbuch konnte nicht vollständig kompiliert werden.\n' >&2
        exit 1
    fi
fi

# Process songsheets (songbook files)
# echo "Verarbeite Songbooks..."
# for songbook_file in *_songbook.lytex; do
#     if [ -f "$songbook_file" ]; then
#         songbook_name="${songbook_file%.lytex}"
#         echo "Verarbeite $songbook_name"
#         lilypond-book --pdf "$songbook_file" >/dev/null 2>&1
#         pdflatex "${songbook_name}.tex" > /dev/null 2>&1
#     fi
# done

rm -r */ 2>/dev/null
rm *.tex lock *.log *.aux *.dep snippet* tmp* 2>/dev/null # *.lytex
cd ..
rm -rf +source/__pycache__* +source/output* 2>/dev/null
