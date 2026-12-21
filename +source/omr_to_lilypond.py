import argparse
import shutil
import subprocess
import sys
import re
from pathlib import Path


def resolve_mxl_path(scan_dir: Path, filename: str) -> Path:
    source = Path(filename)
    if not source.is_absolute():
        source = scan_dir / source
    if source.suffix.lower() not in {".mxl", ".musicxml", ".xml"}:
        raise ValueError(
            f"Unsupported music input {source.name!r}; use an .mxl or .musicxml file."
        )
    if not source.is_file():
        raise FileNotFoundError(f"MusicXML file not found: {source}")
    return source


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
        description="Convert an existing MusicXML/MXL file to LilyPond.",
    )
    parser.add_argument("scan_dir", help="Input directory")
    parser.add_argument("filename", help="MXL/MusicXML filename")
    parser.add_argument("--composer", help="Archive composer folder name")
    parser.add_argument("--title", help="Archive piece folder name")
    parser.add_argument("--voice", help="Optional voice suffix for the output name")
    parser.add_argument(
        "--no-move",
        action="store_true",
        help="Keep the generated LilyPond file in the scan directory",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = make_parser().parse_args(argv)
    repository_root = Path.cwd()
    scan_dir = Path(args.scan_dir)
    if not scan_dir.is_absolute():
        scan_dir = repository_root / scan_dir

    try:
        mxl_path = resolve_mxl_path(scan_dir, args.filename)
        ly_path = mxl_path.with_suffix(".ly")
        convert_musicxml(mxl_path, ly_path)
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
