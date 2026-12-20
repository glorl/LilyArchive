import re
from pathlib import Path


VOICE_FILENAMES = {
    "eins": "Eins",
    "zwei": "Zwei",
    "drei": "Drei",
    "vier": "Vier",
    "bass": "Bass",
}

ASSIGNMENT_PATTERN = re.compile(
    r"(?m)^([ \t]*)([A-Za-z_][A-Za-z0-9_]*)([ \t]*=)([ \t]*)"
)


def _clean_legacy_voice_files(folder: Path) -> list[Path]:
    changed_files = []
    for source in sorted(folder.glob("*.ly")):
        if not source.is_file():
            continue

        prefix, separator, voice_suffix = source.stem.rpartition("_")
        canonical_voice = VOICE_FILENAMES.get(voice_suffix.casefold())
        if not separator or canonical_voice is None:
            continue

        destination = source.with_name(f"{prefix}_{canonical_voice}{source.suffix}")
        if destination != source and destination.exists():
            raise FileExistsError(f"Cannot normalize {source}: {destination} already exists")

        content = source.read_text(encoding="utf-8")
        original_content = content
        assignment = ASSIGNMENT_PATTERN.search(content)
        if assignment:
            variable_name = assignment.group(2)
            voice_match = re.search(
                rf"{re.escape(canonical_voice)}(Instrumental|Vocal)?$",
                variable_name,
                re.IGNORECASE,
            )
            if voice_match:
                if voice_match.group(1) is None:
                    variable_name += "Instrumental"
                    content = (
                        content[:assignment.start(2)]
                        + variable_name
                        + content[assignment.end(2):]
                    )

                assignment = ASSIGNMENT_PATTERN.search(content)
                rhs = content[assignment.end():]
                if rhs.lstrip().startswith(r"\new Voice"):
                    content = content[:assignment.end()] + "{ " + rhs.rstrip() + " }\n"

        if content != original_content:
            source.write_text(content, encoding="utf-8")
            changed_files.append(destination)

        if destination != source:
            source.rename(destination)
            if destination not in changed_files:
                changed_files.append(destination)

    return changed_files


CLEANUP_PROFILES = {
    "Haydn_Introduktion": _clean_legacy_voice_files,
}


def clean_lilypond_sources(foldernames: list[str], lilypond_root: Path) -> list[Path]:
    """Apply the registered cleanup profile for each selected LilyPond folder."""
    changed_files = []
    for foldername in foldernames:
        cleanup = CLEANUP_PROFILES.get(foldername)
        if cleanup is not None:
            changed_files.extend(cleanup(lilypond_root / foldername))
    return changed_files
