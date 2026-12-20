import json
import re
import sqlite3
import sys
from collections.abc import Callable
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

METADATA_COLUMNS = (
    "title",
    "subtitle",
    "composer",
    "parts",
    "parts_long",
    "instrumentname",
    "padding",
    "basicdistance",
    "piece_type",
)


def _parse_list(value: object) -> list[str]:
    if value is None or not str(value).strip():
        return []
    if isinstance(value, list):
        return [str(item) for item in value if item is not None]
    try:
        parsed = json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return [str(value)]
    if parsed is None:
        return []
    if isinstance(parsed, list):
        return [str(item) for item in parsed if item is not None]
    return [str(parsed)]


def _parse_mapping(value: object) -> dict[str, str]:
    if value is None or not str(value).strip():
        return {}
    if isinstance(value, dict):
        return {str(key): str(item) for key, item in value.items()}
    parsed = json.loads(value)
    if not isinstance(parsed, dict):
        raise ValueError(f"Expected a JSON object in piece metadata, got {value!r}")
    return {str(key): str(item) for key, item in parsed.items()}


def _prompt_text(
    input_fn: Callable[[str], str], label: str, default: str | None
) -> str:
    answer = input_fn(f"{label} [{default or ''}]: ").strip()
    return answer or default or ""


def _prompt_list(
    input_fn: Callable[[str], str], label: str, default: list[str]
) -> list[str]:
    shown_default = ", ".join(default) if default else "-"
    answer = input_fn(
        f"{label} [{shown_default}] (comma-separated, '-' for none): "
    ).strip()
    if not answer:
        return default
    if answer == "-":
        return []
    return [item.strip() for item in answer.split(",") if item.strip()]


def _safe_mapping(value: object) -> dict[str, str]:
    try:
        return _parse_mapping(value)
    except (json.JSONDecodeError, TypeError, ValueError):
        return {}


def _complete_missing_metadata(
    metadata: dict[str, object],
    folder_name: str,
    voices: list[str],
    inferred_piece: str,
    inferred_parts: list[str],
    interactive: bool,
    input_fn: Callable[[str], str],
    is_new_entry: bool,
) -> bool:
    parts = _parse_list(metadata.get("parts"))
    if is_new_entry and inferred_parts:
        parts = _prompt_list(input_fn, "Namensbestandteil <part>", inferred_parts)
    metadata["parts"] = parts or None

    parts_long = _parse_list(metadata.get("parts_long"))
    missing = []
    if is_new_entry:
        missing.append("foldername")
    for column in ("title", "composer"):
        if not str(metadata.get(column) or "").strip():
            missing.append(column)
    if parts and (
        len(parts_long) != len(parts)
        or any(not part_long.strip() for part_long in parts_long)
    ):
        missing.append("parts_long")

    mappings = {}
    for column in ("instrumentname", "padding", "basicdistance"):
        mappings[column] = _safe_mapping(metadata.get(column))
        for voice in voices:
            if not mappings[column].get(voice, "").strip():
                missing.append(f"{column}[{voice}]")
    if not str(metadata.get("piece_type") or "").strip():
        missing.append("piece_type")

    if missing and not interactive:
        raise RuntimeError(
            f"Fehlende Pflichtmetadaten für {folder_name}: {', '.join(missing)}. "
            "Interaktiv ausführen, um sie zu ergänzen."
        )

    changed = False
    if is_new_entry:
        entered_folder = input_fn(f"foldername [{folder_name}]: ").strip()
        if entered_folder and entered_folder != folder_name:
            raise ValueError(
                f"foldername muss dem verarbeiteten Ordner entsprechen: {folder_name}"
            )
        changed = True

    if "title" in missing:
        title = _prompt_text(input_fn, "title", inferred_piece)
        if not title or title == "-":
            raise ValueError("title darf nicht leer sein.")
        metadata["title"] = title
        changed = True
    if "composer" in missing:
        composer_default = folder_name.split("_", 1)[0]
        composer = _prompt_text(input_fn, "composer", composer_default)
        if not composer or composer == "-":
            raise ValueError("composer darf nicht leer sein.")
        metadata["composer"] = composer
        changed = True

    if is_new_entry and inferred_parts:
        changed = True
    parts = _parse_list(metadata.get("parts"))
    parts_long = _parse_list(metadata.get("parts_long"))
    if parts and (
        len(parts_long) != len(parts)
        or any(not part_long.strip() for part_long in parts_long)
    ):
        parts_long = _prompt_list(input_fn, "parts_long", parts)
        if len(parts_long) != len(parts):
            raise ValueError("parts_long muss für jeden Part genau einen Anzeigenamen haben.")
        metadata["parts_long"] = parts_long
        changed = True
    elif parts_long:
        metadata["parts_long"] = parts_long
    else:
        metadata["parts_long"] = None

    for column, fallback in (
        ("instrumentname", None),
        ("padding", "3.2"),
        ("basicdistance", "2"),
    ):
        values = mappings[column]
        for voice in voices:
            if values.get(voice, "").strip():
                continue
            default = voice if fallback is None else fallback
            value = _prompt_text(input_fn, f"{column} für {voice}", default)
            if not value or value == "-":
                raise ValueError(f"{column} für {voice} darf nicht leer sein.")
            values[voice] = value
            changed = True
        metadata[column] = values

    if "piece_type" in missing:
        piece_type = _prompt_text(input_fn, "piece_type", "bookpart")
        if not piece_type or piece_type == "-":
            raise ValueError("piece_type darf nicht leer sein.")
        metadata["piece_type"] = piece_type
        changed = True

    return changed


def _voice_files(folder: Path) -> list[tuple[Path, str, str]]:
    files = []
    for source in sorted(folder.glob("*.ly")):
        if not source.is_file():
            continue
        prefix, separator, suffix = source.stem.rpartition("_")
        voice = VOICE_FILENAMES.get(suffix.casefold())
        if separator and voice:
            files.append((source, prefix, voice))
    return files


def _infer_parts(
    voice_files: list[tuple[Path, str, str]],
    source_contents: dict[Path, str] | None = None,
) -> list[str]:
    parts = []
    seen_parts = set()
    for source, prefix, voice in voice_files:
        content = (
            source_contents[source]
            if source_contents is not None and source in source_contents
            else source.read_text(encoding="utf-8")
        )
        base = f"{prefix}{voice}".casefold()
        for assignment in ASSIGNMENT_PATTERN.finditer(content):
            name = assignment.group(2)
            if name.casefold().startswith(base):
                part = name[len(base):]
                if part and part.casefold() not in seen_parts:
                    parts.append(part)
                    seen_parts.add(part.casefold())
    return parts


def _matching_brace_end(content: str, opening: int) -> int | None:
    depth = 0
    in_string = False
    escaped = False
    line_comment = False
    block_comment = False
    index = opening
    while index < len(content):
        if block_comment:
            if content.startswith("%}", index):
                block_comment = False
                index += 2
                continue
        elif line_comment:
            if content[index] == "\n":
                line_comment = False
        elif in_string:
            if escaped:
                escaped = False
            elif content[index] == "\\":
                escaped = True
            elif content[index] == '"':
                in_string = False
        elif content.startswith("%{", index):
            block_comment = True
            index += 2
            continue
        elif content[index] == "%":
            line_comment = True
        elif content[index] == '"':
            in_string = True
        elif content[index] == "{":
            depth += 1
        elif content[index] == "}":
            depth -= 1
            if depth == 0:
                return index + 1
        index += 1
    return None


def _top_level_assignments(content: str) -> list[tuple[str, str]]:
    assignments = list(ASSIGNMENT_PATTERN.finditer(content))
    blocks = []
    for index, assignment in enumerate(assignments):
        opening = content.find("{", assignment.end())
        next_assignment = (
            assignments[index + 1].start()
            if index + 1 < len(assignments)
            else len(content)
        )
        if opening < 0 or next_assignment < opening:
            continue
        end = _matching_brace_end(content, opening)
        if end is None:
            raise ValueError(
                f"Unclosed LilyPond assignment block for {assignment.group(2)!r}"
            )
        blocks.append((assignment.group(2), content[assignment.end():end]))
    return blocks


def _bookpart_blocks(content: str) -> list[str]:
    blocks = []
    for match in re.finditer(r"\\bookpart\s*\{", content):
        opening = content.find("{", match.start())
        end = _matching_brace_end(content, opening)
        if end is None:
            raise ValueError("Unclosed LilyPond \\bookpart block")
        blocks.append(content[opening:end])
    return blocks


def _part_identifier(name: str, piece_prefix: str, voice: str) -> str:
    words = re.findall(r"[A-Za-z0-9]+", name)
    identifier = "".join(word[0].upper() + word[1:] for word in words)
    base = f"{piece_prefix}{voice}"
    if identifier.casefold().startswith(base.casefold()):
        identifier = identifier[len(base):]
    if not identifier:
        raise ValueError(
            f"Cannot infer a part name from LilyPond assignment {name!r}"
        )
    return identifier


def _strip_local_formatting(content: str) -> str:
    content = re.sub(
        r"\\hideNotes\b(?P<body>.*?)\\unHideNotes\b",
        lambda match: re.sub(
            r"\\grace\s*(?:\{[^{}]*\}|[^\s{}]+)", "", match.group("body")
        ),
        content,
        flags=re.DOTALL,
    )
    content = re.sub(
        r"(?m)^[ \t]*\\(?:set Score\.rehearsalMarkFormatter|"
        r"accidentalStyle|defaultTimeSignature|compressEmptyMeasures|"
        r"override|revert|stemUp|stemDown|stemNeutral|voiceOne|voiceTwo|"
        r"hideNotes|unHideNotes)[^\n]*(?:\n|$)",
        "",
        content,
    )
    content = re.sub(r"\\(?:startMeasureCount|stopMeasureCount)\b\s*", "", content)
    content = re.sub(
        r"(?m)^[ \t]*% This hidden grace note is required[^\n]*(?:\n|$)",
        "",
        content,
    )
    return content


def _embedded_score_sources(
    folder: Path, voice_files: list[tuple[Path, str, str]]
) -> dict[Path, str] | None:
    source_contents = {
        source: source.read_text(encoding="utf-8")
        for source, _, _ in voice_files
    }
    all_content = "\n".join(source_contents.values())
    has_bookparts = bool(re.search(r"\\bookpart\b", all_content))
    has_paper = bool(re.search(r"\\paper\s*\{", all_content))
    has_layout = bool(re.search(r"\\layout\s*\{", all_content))
    if not has_bookparts or not has_paper or not has_layout:
        return None

    languages = set(
        re.findall(r'(?m)^[ \t]*\\language[ \t]+"([^"]+)"', all_content)
    )
    if len(languages) > 1:
        raise ValueError(
            f"Conflicting LilyPond languages in embedded score folder {folder}: "
            f"{', '.join(sorted(languages))}"
        )
    language = next(iter(languages), None)

    bookparts = [
        block
        for content in source_contents.values()
        for block in _bookpart_blocks(content)
    ]
    references = {
        name
        for block in bookparts
        for name in re.findall(r"\\([A-Za-z_][A-Za-z0-9_]*)", block)
    }
    changes = {}
    generated_names = set()
    for source, prefix, voice in voice_files:
        assignments = _top_level_assignments(source_contents[source])
        retained = [
            (name, value)
            for name, value in assignments
            if name in references
        ]
        if not retained:
            raise ValueError(
                f"Embedded score format in {folder} has no bookpart-referenced "
                f"music assignment in {source.name}"
            )

        normalized = []
        for name, value in retained:
            part = _part_identifier(name, prefix, voice)
            normalized_name = f"{prefix}{voice}{part}"
            if normalized_name.casefold() in generated_names:
                raise ValueError(
                    f"Duplicate normalized LilyPond assignment {normalized_name!r} "
                    f"in {folder}"
                )
            generated_names.add(normalized_name.casefold())
            value = value.strip()
            if language:
                opening = value.find("{")
                if opening < 0:
                    raise ValueError(
                        f"Cannot preserve LilyPond language for assignment {name!r}"
                    )
                value = (
                    value[:opening + 1]
                    + f'\n\\language "{language}"\n'
                    + value[opening + 1:]
                )
            normalized.append(f"{normalized_name} = {value}")
        changes[source] = _strip_local_formatting(
            "\n\n".join(normalized) + "\n"
        )
    return changes


def _metadata_from_row(row: tuple[object, ...]) -> dict[str, object]:
    return dict(zip(METADATA_COLUMNS, row))


def _save_metadata(
    connection: sqlite3.Connection,
    folder_name: str,
    metadata: dict[str, object],
    insert: bool,
) -> None:
    values = []
    for column in METADATA_COLUMNS:
        value = metadata[column]
        if column in {"parts", "parts_long"}:
            value = json.dumps(value, ensure_ascii=False) if value else None
        elif column in {"instrumentname", "padding", "basicdistance"}:
            value = json.dumps(value, ensure_ascii=False)
        values.append(value)

    if insert:
        columns = ", ".join(("foldername", *METADATA_COLUMNS))
        placeholders = ", ".join("?" for _ in range(len(values) + 1))
        connection.execute(
            f"INSERT INTO pieces ({columns}) VALUES ({placeholders})",
            (folder_name, *values),
        )
    else:
        updates = ", ".join(f"{column} = ?" for column in METADATA_COLUMNS)
        connection.execute(
            f"UPDATE pieces SET {updates} WHERE foldername = ?",
            (*values, folder_name),
        )
    connection.commit()


def _piece_metadata(
    connection: sqlite3.Connection,
    folder_name: str,
    voice_files: list[tuple[Path, str, str]],
    interactive: bool,
    input_fn: Callable[[str], str],
    source_contents: dict[Path, str] | None = None,
) -> tuple[dict[str, object], bool, bool]:
    prefixes = list(dict.fromkeys(prefix for _, prefix, _ in voice_files))
    inferred_piece = prefixes[0] if prefixes else folder_name.split("_", 1)[-1]
    voices = list(dict.fromkeys(voice for _, _, voice in voice_files))
    row = connection.execute(
        f"SELECT {', '.join(METADATA_COLUMNS)} FROM pieces WHERE foldername = ?",
        (folder_name,),
    ).fetchall()
    if len(row) > 1:
        raise ValueError(f"Multiple pieces.sqlite entries found for {folder_name}")

    if row:
        metadata = _metadata_from_row(row[0])
        is_new_entry = False
        inferred_parts = []
    else:
        if not interactive:
            raise RuntimeError(
                f"Kein pieces.sqlite-Eintrag für {folder_name}; "
                "zum Anlegen interaktiv ausführen."
            )
        inferred_parts = _infer_parts(voice_files, source_contents)
        metadata = {
            "title": None,
            "subtitle": None,
            "composer": None,
            "parts": inferred_parts or None,
            "parts_long": None,
            "instrumentname": None,
            "padding": None,
            "basicdistance": None,
            "piece_type": None,
        }
        is_new_entry = True

    piece_prefixes = {prefix.casefold() for prefix in prefixes}
    inferred_parts = [
        part
        for part in inferred_parts
        if part.casefold() not in piece_prefixes
    ]
    parts = [
        part
        for part in _parse_list(metadata.get("parts"))
        if part.casefold() not in piece_prefixes
    ]
    metadata["parts"] = parts or None
    if not parts and len(prefixes) > 1:
        raise ValueError(
            f"parts ist leer für {folder_name}, aber mehrere Stücke wurden erkannt: "
            f"{', '.join(prefixes)}. Teile in pieces.sqlite eintragen, bevor "
            "die Namen bereinigt werden."
        )

    changed = _complete_missing_metadata(
        metadata,
        folder_name,
        voices,
        inferred_piece,
        inferred_parts,
        interactive,
        input_fn,
        is_new_entry,
    )
    return metadata, is_new_entry or changed, is_new_entry


def _part_for_assignment(
    name: str,
    piece_prefix: str,
    voice: str,
    parts: list[str],
    interactive: bool,
    input_fn: Callable[[str], str],
) -> str:
    if not parts:
        return ""

    base = f"{piece_prefix}{voice}"
    if not name.casefold().startswith(base.casefold()):
        raise ValueError(
            f"Zuweisung {name!r} passt nicht zum erwarteten Namensanfang {base!r}."
        )

    tail = name[len(base):]
    for part in parts:
        if tail.casefold() == part.casefold():
            return part
    if len(parts) == 1:
        return parts[0]
    if not interactive:
        raise ValueError(
            f"Could not match part suffix in {name!r} to pieces.sqlite parts {parts!r}"
        )

    answer = input_fn(
        f"Part für {name!r} wählen ({', '.join(parts)}; '-' für keinen): "
    ).strip()
    if answer == "-":
        return ""
    for part in parts:
        if answer.casefold() == part.casefold():
            return part
    raise ValueError(f"{answer!r} is not one of the configured parts: {parts!r}")


def _normalize_assignments(
    content: str,
    piece_prefix: str,
    voice: str,
    parts: list[str],
    interactive: bool,
    input_fn: Callable[[str], str],
) -> tuple[str, set[str]]:
    assignments = list(ASSIGNMENT_PATTERN.finditer(content))
    if not assignments:
        if not parts:
            raise ValueError(
                "Keine LilyPond-Zuweisung gefunden; Stück ohne parts nicht zuordenbar."
            )
        return content, set()

    output = []
    cursor = 0
    suffixes = set()
    for index, assignment in enumerate(assignments):
        end = assignments[index + 1].start() if index + 1 < len(assignments) else len(content)
        output.append(content[cursor:assignment.start()])
        old_name = assignment.group(2)
        if not parts:
            base = f"{piece_prefix}{voice}"
            if not old_name.casefold().startswith(base.casefold()):
                raise ValueError(
                    f"Zuweisung {old_name!r} passt nicht zu {base}; "
                    "parts ist leer und eine Zuordnung ist nicht möglich."
                )
            suffix = old_name[len(base):]
            if suffix:
                suffixes.add(suffix.casefold())
        part = _part_for_assignment(
            old_name, piece_prefix, voice, parts, interactive, input_fn
        )
        new_name = f"{piece_prefix}{voice}{part}"
        output.append(
            content[assignment.start(1):assignment.start(2)]
            + new_name
            + content[assignment.end(2):assignment.end()]
        )
        rhs = content[assignment.end():end]
        stripped_rhs = rhs.rstrip()
        if stripped_rhs.lstrip().startswith(r"\new Voice"):
            rhs = "{ " + stripped_rhs + " }\n"
        output.append(rhs)
        cursor = end
    output.append(content[cursor:])
    return "".join(output), suffixes


def _prepare_legacy_voice_files(
    folder: Path,
    metadata: dict[str, object],
    interactive: bool,
    input_fn: Callable[[str], str],
    source_contents: dict[Path, str] | None = None,
) -> list[tuple[Path, Path, str]]:
    changes = []
    instruments = _parse_mapping(metadata.get("instrumentname"))
    voice_names = {voice.casefold(): voice for voice in instruments}
    parts = _parse_list(metadata.get("parts"))
    suffixes = set()

    for source, piece_prefix, file_voice in _voice_files(folder):
        voice = voice_names.get(file_voice.casefold(), file_voice)
        destination = source.with_name(f"{piece_prefix}_{voice}{source.suffix}")
        if destination != source and destination.exists():
            raise FileExistsError(f"Cannot normalize {source}: {destination} already exists")

        file_content = source.read_text(encoding="utf-8")
        original_content = (
            source_contents[source]
            if source_contents is not None and source in source_contents
            else file_content
        )
        content, file_suffixes = _normalize_assignments(
            original_content, piece_prefix, voice, parts, interactive, input_fn
        )
        suffixes.update(file_suffixes)
        if content != file_content or destination != source:
            changes.append((source, destination, content))

    if not parts and len(suffixes) > 1:
        raise ValueError(
            f"Mehrere nicht zuordenbare Teile in {folder.name}, obwohl parts leer ist: "
            f"{', '.join(sorted(suffixes))}. parts in pieces.sqlite ergänzen."
        )

    return changes


CLEANUP_PROFILES = {
    "Haydn_Introduktion": _prepare_legacy_voice_files,
}


def clean_lilypond_sources(
    foldernames: list[str],
    lilypond_root: Path,
    connection: sqlite3.Connection,
    input_fn: Callable[[str], str] | None = None,
    interactive: bool | None = None,
) -> list[Path]:
    """Clean selected sources using their pieces.sqlite metadata."""
    prompt = input_fn or input
    if interactive is None:
        interactive = sys.stdin.isatty()

    changed_files = []
    for foldername in foldernames:
        cleanup = CLEANUP_PROFILES.get(foldername)
        folder = lilypond_root / foldername
        if not folder.is_dir():
            if cleanup is not None:
                raise FileNotFoundError(f"LilyPond folder not found: {folder}")
            continue
        voice_files = _voice_files(folder)
        if not voice_files:
            if cleanup is not None:
                raise ValueError(f"No recognized voice .ly files found in {folder}")
            continue
        source_contents = _embedded_score_sources(folder, voice_files)
        if cleanup is None and source_contents is None:
            continue
        if cleanup is None:
            cleanup = _prepare_legacy_voice_files
        metadata, save_metadata, is_new_entry = _piece_metadata(
            connection,
            foldername,
            voice_files,
            interactive,
            prompt,
            source_contents,
        )
        changes = cleanup(
            folder, metadata, interactive, prompt, source_contents
        )
        if save_metadata:
            _save_metadata(connection, foldername, metadata, insert=is_new_entry)
        for source, destination, content in changes:
            if content != source.read_text(encoding="utf-8"):
                source.write_text(content, encoding="utf-8")
            if destination != source:
                source.rename(destination)
            changed_files.append(destination)
    return changed_files
