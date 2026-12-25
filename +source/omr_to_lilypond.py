import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


MUSICXML_EXTENSIONS = {".mxl", ".musicxml", ".xml"}
IMAGE_EXTENSIONS = {".bmp", ".jpeg", ".jpg", ".pdf", ".png", ".tif", ".tiff"}
SUPPORTED_INPUT_EXTENSIONS = MUSICXML_EXTENSIONS | IMAGE_EXTENSIONS


def resolve_input_path(scan_dir: Path, filename: str) -> Path:
    source = Path(filename)
    if not source.is_absolute():
        source = scan_dir / source
    if source.suffix.lower() not in SUPPORTED_INPUT_EXTENSIONS:
        raise ValueError(
            f"Unsupported input {source.name!r}; use MusicXML or a supported "
            "image/PDF file."
        )
    if not source.is_file():
        raise FileNotFoundError(f"Input file not found: {source}")
    return source


def convert_image_to_musicxml(image_path: Path, output_dir: Path) -> Path:
    audiveris = shutil.which("audiveris")
    if audiveris is None:
        raise RuntimeError(
            "Audiveris wurde nicht gefunden. Installiere Audiveris und stelle "
            "sicher, dass der Befehl 'audiveris' im PATH liegt."
        )

    result = subprocess.run(
        [
            audiveris,
            "-batch",
            "-export",
            "-output",
            str(output_dir),
            str(image_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "Audiveris failed:\n"
            f"{result.stderr.strip() or result.stdout.strip() or 'No details provided.'}"
        )

    musicxml_files = sorted(
        path
        for path in output_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in MUSICXML_EXTENSIONS
    )
    if not musicxml_files:
        raise RuntimeError("Audiveris completed without exporting a MusicXML file.")
    if len(musicxml_files) > 1:
        choices = "\n".join(str(path) for path in musicxml_files)
        raise RuntimeError(
            "Audiveris exported multiple scores; select one score in Audiveris "
            f"and try again:\n{choices}"
        )
    return musicxml_files[0]


def convert_musicxml(mxl_path: Path, output_path: Path) -> None:
    converter = shutil.which("musicxml2ly")
    if converter is None:
        raise RuntimeError(
            "musicxml2ly wurde nicht gefunden. LilyPond muss installiert sein."
        )
    result = subprocess.run(
        [converter, str(mxl_path), "-o", str(output_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "musicxml2ly failed:\n"
            f"{result.stderr.strip() or result.stdout.strip()}"
        )


def cleanup_generated_lilypond(output_path: Path) -> None:
    if not output_path.is_file():
        raise FileNotFoundError(f"Generated LilyPond file not found: {output_path}")
    text = output_path.read_text(encoding="utf-8")
    text = re.sub(
        r"(?m)^[ \t]*\\(?:stemUp|stemDown)[ \t]*\n?",
        "",
        text,
    )
    output_path.write_text(text, encoding="utf-8")


def move_to_archive(
    ly_file: Path,
    lilypond_root: Path,
    composer: str,
    title: str,
    rename_to: str | None = None,
) -> Path:
    composer = composer.strip()
    title = title.strip()
    if not composer or not title:
        raise ValueError("Composer and title must not be empty.")
    folder = lilypond_root / f"{composer}_{title}"
    folder.mkdir(parents=True, exist_ok=True)
    destination = folder / (rename_to or ly_file.name)
    if destination.exists():
        raise FileExistsError(f"Destination already exists: {destination}")
    shutil.move(str(ly_file), destination)
    return destination


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Convert a score image/PDF or MusicXML file to LilyPond.",
    )
    parser.add_argument("scan_dir", help="Directory containing the input file")
    parser.add_argument(
        "filename",
        help="MusicXML, image (.bmp/.jpg/.jpeg/.png/.tif/.tiff), or PDF",
    )
    parser.add_argument("--composer", help="Archive composer folder name")
    parser.add_argument("--title", help="Archive piece folder name")
    parser.add_argument("--voice", help="Optional voice suffix for the output name")
    parser.add_argument(
        "--no-move",
        action="store_true",
        help="Keep the generated LilyPond file next to the input",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = make_parser().parse_args(argv)
    repository_root = Path.cwd()
    scan_dir = Path(args.scan_dir)
    if not scan_dir.is_absolute():
        scan_dir = repository_root / scan_dir

    try:
        input_path = resolve_input_path(scan_dir, args.filename)
        ly_path = input_path.with_suffix(".ly")
        if input_path.suffix.lower() in MUSICXML_EXTENSIONS:
            convert_musicxml(input_path, ly_path)
        else:
            with tempfile.TemporaryDirectory(prefix="lilyarchive-audiveris-") as temp_dir:
                musicxml_path = convert_image_to_musicxml(input_path, Path(temp_dir))
                convert_musicxml(musicxml_path, ly_path)
        cleanup_generated_lilypond(ly_path)

        if args.no_move:
            print(f"LilyPond-Datei erzeugt: {ly_path}")
            return 0

        composer = args.composer or input("Nachname vom Komponist: ").strip()
        title = args.title or input("Kurztitel vom Stück: ").strip()
        rename_to = None
        if args.voice:
            voice = args.voice.strip()
            if voice:
                rename_to = f"{title}_{voice}.ly"

        destination = move_to_archive(
            ly_path,
            repository_root / "+lilypond",
            composer,
            title,
            rename_to,
        )
        print(f"LilyPond-Datei abgelegt: {destination}")
        return 0
    except (FileNotFoundError, FileExistsError, RuntimeError, ValueError) as error:
        print(f"Fehler: {error}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
