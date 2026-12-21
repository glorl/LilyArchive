import gradio as gr
import subprocess
from pathlib import Path
import shutil
import os

def process_omr(musicxml_file):
    if musicxml_file is None:
        return "Keine MusicXML-Datei ausgewählt.", None

    uploaded_path = Path(musicxml_file)
    if uploaded_path.suffix.lower() not in {".mxl", ".musicxml", ".xml"}:
        return "Bitte eine .mxl-, .musicxml- oder .xml-Datei auswählen.", None

    working_dir = Path("omr_output")
    working_dir.mkdir(exist_ok=True)

    saved = working_dir / uploaded_path.name
    shutil.copy(uploaded_path, saved)

    cmd = [
        "python3",
        os.path.join("+source", "omr_to_lilypond.py"),
        str(working_dir),
        saved.name,
        "--no-move",
    ]
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        check=False,
    )

    ly_files = list(working_dir.glob("*.ly"))
    if result.returncode != 0 or not ly_files:
        return result.stderr.strip() or "Keine LilyPond-Datei erzeugt.", None

    ly_file = ly_files[0]

    return result.stdout or "Konvertierung abgeschlossen.", str(ly_file)

iface = gr.Interface(
    fn=process_omr,
    inputs=gr.File(type="filepath", label="MXL-/MusicXML-Datei hochladen"),
    outputs=[
        gr.Textbox(label="Protokoll (Terminal)"),
        gr.File(label="LilyPond-Datei")
    ],
    title="MusicXML → LilyPond Konverter"
)

iface.launch()
