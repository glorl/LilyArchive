import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

import gradio as gr

from omr_to_lilypond import SUPPORTED_INPUT_EXTENSIONS


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
CONVERTER_SCRIPT = Path(__file__).resolve().with_name("omr_to_lilypond.py")


def process_omr(score_file):
    if score_file is None:
        return "Keine Noten- oder Bilddatei ausgewählt.", None

    uploaded_path = Path(score_file)
    output_dir = REPOSITORY_ROOT / "omr_output"
    output_dir.mkdir(exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="lilyarchive-omr-") as temporary_directory:
        working_dir = Path(temporary_directory)
        saved = working_dir / uploaded_path.name
        shutil.copy2(uploaded_path, saved)

        result = subprocess.run(
            [
                sys.executable,
                str(CONVERTER_SCRIPT),
                str(working_dir),
                saved.name,
                "--no-move",
            ],
            cwd=REPOSITORY_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

        ly_file = saved.with_suffix(".ly")
        if result.returncode != 0 or not ly_file.is_file():
            message = result.stderr.strip() or result.stdout.strip()
            return message or "Keine LilyPond-Datei erzeugt.", None

        output_file = output_dir / f"{uploaded_path.stem}-{uuid.uuid4().hex[:8]}.ly"
        shutil.move(str(ly_file), output_file)

    return result.stdout or "Konvertierung abgeschlossen.", str(output_file)


iface = gr.Interface(
    fn=process_omr,
    inputs=gr.File(
        type="filepath",
        file_types=sorted(SUPPORTED_INPUT_EXTENSIONS),
        label="Notenbild, PDF oder MusicXML-Datei hochladen",
    ),
    outputs=[
        gr.Textbox(label="Protokoll (Terminal)"),
        gr.File(label="LilyPond-Datei"),
    ],
    title="Notenbild/MusicXML → LilyPond Konverter",
)

iface.launch()
