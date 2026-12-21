import json
import re
import sqlite3
import sys
from collections.abc import Callable
from dataclasses import dataclass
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

INCLUDE_MODULES = {
    "breaks": "breaks.ly",
    "dynamics": "dynamics.ly",
    "expressive": "expressive-markups.ly",
    "rhythm": "rhythmark.ly",
    "scoop": "scoop.ly",
    "scoop_monti": "scoop-monti.ly",
    "tempo": "tempo-markups.ly",
}

SHARED_COMMAND_CATEGORIES = {
    "scoop": "scoop",
    "scoopMonti": "scoop_monti",
    "ternaer": "rhythm",
}

SHARED_COMMAND_SCHEME_DEFINITIONS = {
    "scoop": "#(define (scoop-stencil",
    "scoopMonti": "#(define (scoop-monti-stencil",
}

DYNAMIC_TERMS = (
    "cresc",
    "dim",
    "forza",
    "ffz",
    "ffp",
    "smorz",
)

TEMPO_TERMS = (
    "accel",
    "allargando",
    "lento",
    "mosso",
    "rall",
    "rit",
    "string",
    "tempo",
)


@dataclass
class EmbeddedScoreCleanup:
    source_contents: dict[Path, str]
    include_definitions: dict[str, dict[str, str]]
    no_op_commands: set[str]
    required_include_commands: set[str]
    extra_source_changes: dict[Path, str]
    inferred_parts: list[str]
    inferred_voices: list[str]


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
    skip_until = 0
    for assignment in assignments:
        if assignment.start() < skip_until:
            continue
        line_end = content.find("\n", assignment.end())
        if line_end < 0:
            line_end = len(content)
        line_value = content[assignment.end():line_end]
        opening = line_value.find("{")
        if opening < 0:
            if assignment.group(2) == "ternaer":
                opening = content.find("{", assignment.end())
                if opening < 0:
                    continue
            else:
                if assignment.group(2) in {"scoop", "scoopMonti"}:
                    blocks.append((assignment.group(2), line_value))
                    skip_until = line_end
                continue
        else:
            opening += assignment.end()
        end = _matching_brace_end(content, opening)
        if end is None:
            raise ValueError(
                f"Unclosed LilyPond assignment block for {assignment.group(2)!r}"
            )
        blocks.append((assignment.group(2), content[assignment.end():end]))
        skip_until = end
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


def _is_empty_command_definition(value: str) -> bool:
    opening = value.find("{")
    if opening < 0:
        return False
    end = _matching_brace_end(value, opening)
    return end is not None and not value[opening + 1:end - 1].strip()


def _strip_no_op_commands(content: str, command_names: set[str]) -> str:
    for name in command_names:
        content = re.sub(rf"\\{re.escape(name)}\b", "", content)
    return content


def _is_reusable_command_definition(value: str) -> bool:
    lowered = value.casefold()
    return (
        r"\markup" in lowered
        or r"\break" in lowered
        or r"\pagebreak" in lowered
        or r"\override" in lowered
        or "define-music-function" in lowered
        or r"\tuplet" in lowered
        or r"\acciaccatura" in lowered
    )


def _classify_command_definition(name: str, value: str) -> str:
    if name in SHARED_COMMAND_CATEGORIES:
        return SHARED_COMMAND_CATEGORIES[name]
    lowered = f"{name} {value}".casefold()
    if re.search(r"\\(?:pagebreak|break)\b", value, re.IGNORECASE):
        return "breaks"
    if any(
        marker in lowered
        for marker in ("define-music-function", r"\tuplet", r"\acciaccatura")
    ):
        return "rhythm"

    dynamic = r"\dynamic" in lowered or any(
        term in lowered for term in DYNAMIC_TERMS
    )
    tempo = any(term in lowered for term in TEMPO_TERMS)
    if dynamic and tempo:
        raise ValueError(
            f"Cannot classify command {name!r}: it mixes dynamic and tempo marks"
        )
    if dynamic:
        return "dynamics"
    if tempo:
        return "tempo"
    if r"\markup" in lowered:
        return "expressive"
    raise ValueError(
        f"Cannot classify reusable LilyPond command {name!r}; "
        "add an explicit category rule in lilypond_cleaner.py"
    )


def _collect_include_definitions(
    source_contents: dict[Path, str],
    music_assignments: dict[str, str],
    music_names: set[str],
) -> tuple[dict[str, dict[str, str]], set[str], set[str]]:
    definitions = {}
    all_names = set()
    no_op_commands = set()
    music_references = set()

    for content in source_contents.values():
        for name, value in _top_level_assignments(content):
            all_names.add(name)
            if name in music_names:
                continue
            if name in {"scoop", "scoopMonti"}:
                continue
            if _is_empty_command_definition(value):
                no_op_commands.add(name)
                continue
            if not _is_reusable_command_definition(value):
                continue
            category = _classify_command_definition(name, value)
            previous = definitions.get(name)
            if previous is not None:
                previous_category, previous_value = previous
                if (
                    previous_category != category
                    or _canonicalize_lilypond(previous_value)
                    != _canonicalize_lilypond(value)
                ):
                    raise ValueError(
                        f"Conflicting local definitions found for command {name!r}"
                    )
            else:
                definitions[name] = (category, value.strip())

    for value in music_assignments.values():
        music_references.update(
            re.findall(r"\\([A-Za-z_][A-Za-z0-9_]*)", value)
        )
    required_include_commands = music_references & set(SHARED_COMMAND_CATEGORIES)
    unclassified = (
        music_references
        & all_names
        - set(definitions)
        - music_names
        - no_op_commands
        - required_include_commands
    )
    if unclassified:
        raise ValueError(
            "Unclassified local commands used by the music: "
            f"{', '.join(sorted(unclassified))}. Add a category rule in "
            "lilypond_cleaner.py before cleaning this source."
        )
    conflicting_definitions = no_op_commands & set(definitions)
    if conflicting_definitions:
        raise ValueError(
            "Conflicting empty and reusable definitions found for command(s): "
            f"{', '.join(sorted(conflicting_definitions))}"
        )

    grouped = {category: {} for category in INCLUDE_MODULES}
    for name, (category, value) in definitions.items():
        grouped[category][name] = value
    return (
        {category: values for category, values in grouped.items() if values},
        no_op_commands,
        required_include_commands,
    )


def _normalize_lilypond_identifier(value: str) -> str:
    words = re.findall(r"[A-Za-z0-9]+", value, flags=re.UNICODE)
    if not words:
        raise ValueError(f"Cannot normalize LilyPond identifier from {value!r}")
    identifier = "".join(
        word if word.isdigit() or word[0].isdigit()
        else word[0].upper() + word[1:]
        for word in words
    )
    return "_" + identifier if identifier[0].isdigit() else identifier


def _infer_extra_score_part(source: Path, content: str) -> str:
    header = re.search(r"\\header\s*\{(?P<body>.*?)\n?\}", content, re.DOTALL)
    if header:
        title = re.search(
            r'(?m)^\s*title\s*=\s*"([^"]+)"', header.group("body")
        )
        if title:
            return title.group(1).strip()
    stem = re.sub(r"^\d+[_\-. ]*", "", source.stem)
    return stem.replace("_", " ").strip() or source.stem


def _infer_extra_score_voice(name: str, available_voices: list[str]) -> str | None:
    lowered = name.casefold()
    for roman, voice_name in (
        ("iii", "Drei"),
        ("iv", "Vier"),
        ("ii", "Zwei"),
        ("i", "Eins"),
    ):
        if lowered.endswith("_" + roman) or lowered.endswith(roman):
            if voice_name in available_voices:
                return voice_name
    if lowered.endswith("_bass") or lowered.endswith("bass"):
        if "Bass" in available_voices:
            return "Bass"
    aliases = {
        "eins": ("eins", "clarinet i", "clarinet_i", "clarinet 1", "clarinet1"),
        "zwei": ("zwei", "clarinet ii", "clarinet_ii", "clarinet 2", "clarinet2"),
        "drei": ("drei", "clarinet iii", "clarinet_iii", "clarinet 3", "clarinet3"),
        "vier": ("vier", "clarinet iv", "clarinet_iv", "clarinet 4", "clarinet4"),
        "bass": ("bass", "basso"),
    }
    for voice in available_voices:
        for alias in aliases.get(voice.casefold(), (voice.casefold(),)):
            if alias in lowered:
                return voice
    return None


def _embedded_score_sources(
    folder: Path, voice_files: list[tuple[Path, str, str]]
) -> EmbeddedScoreCleanup | None:
    source_contents = {
        source: source.read_text(encoding="utf-8")
        for source, _, _ in voice_files
    }
    all_content = "\n".join(source_contents.values())
    has_bookparts = bool(re.search(r"\\bookpart\b", all_content))
    has_paper = bool(re.search(r"\\paper\s*\{", all_content))
    has_layout = bool(re.search(r"\\layout\s*\{", all_content))
    conventional_embedded = has_bookparts and has_paper and has_layout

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
    music_assignments = {}
    music_names = set()
    generated_names = set()
    for source, prefix, voice in voice_files:
        for name, _ in _top_level_assignments(source_contents[source]):
            if name.casefold().startswith(f"{prefix}{voice}".casefold()):
                music_names.add(name)
    for source, prefix, voice in voice_files:
        if not conventional_embedded:
            continue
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
            normalized_name = (
                f"{prefix}{voice}{_normalize_lilypond_identifier(part)}"
            )
            if normalized_name.casefold() in generated_names:
                raise ValueError(
                    f"Duplicate normalized LilyPond assignment {normalized_name!r} "
                    f"in {folder}"
                )
            generated_names.add(normalized_name.casefold())
            music_names.add(name)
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
            music_assignments[normalized_name] = value
            normalized.append(f"{normalized_name} = {value}")
        changes[source] = _strip_local_formatting(
            "\n\n".join(normalized) + "\n"
        )
    include_definitions, no_op_commands, required_include_commands = (
        _collect_include_definitions(
            source_contents, music_assignments, music_names
        )
    )
    for source, content in changes.items():
        changes[source] = _strip_no_op_commands(content, no_op_commands)
    for definitions in include_definitions.values():
        for name, value in definitions.items():
            definitions[name] = _strip_no_op_commands(value, no_op_commands)

    extra_source_changes = {}
    inferred_parts = []
    inferred_voices = []
    known_sources = {source for source, _, _ in voice_files}
    conventional_prefixes = list(dict.fromkeys(prefix for _, prefix, _ in voice_files))
    conventional_voices = list(dict.fromkeys(voice for _, _, voice in voice_files))
    available_voices = list(dict.fromkeys((*conventional_voices, "Bass")))

    for source in sorted(folder.glob("*.ly")):
        if source in known_sources or not source.is_file():
            continue
        content = source.read_text(encoding="utf-8")
        is_full_score = bool(re.search(r"\\paper\s*\{", content)) and (
            re.search(r"\\header\s*\{", content)
            or re.search(r"\\layout\s*\{", content)
            or re.search(r"\\bookpart\b", content)
        )
        if not is_full_score:
            is_full_score = bool(re.match(r"^\d+[_\-. ]", source.stem))
        if not is_full_score:
            continue

        part = _infer_extra_score_part(source, content)
        part_key = _canonicalize_lilypond(part).casefold()
        if conventional_prefixes:
            prefix = conventional_prefixes[0]
        else:
            prefix = re.sub(r"^\d+[_\-. ]*", "", source.stem).replace("_", "")
        part_identifier = _normalize_lilypond_identifier(part)

        def normalize_assignment_name(match: re.Match[str]) -> str:
            indentation = match.group(1)
            old_name = match.group(2).strip()
            separator = match.group(3)
            rhs = match.group(4)
            if not rhs.lstrip().startswith("{"):
                return match.group(0)
            voice = _infer_extra_score_voice(old_name, available_voices)
            if voice is None:
                return match.group(0)
            return (
                f"{indentation}{prefix}{voice}{part_identifier}"
                f"{separator}{rhs}"
            )

        content = re.sub(
            r"(?m)^([ \t]*)([^=\n]+?)([ \t]*=[ \t]*)(\{.*)$",
            normalize_assignment_name,
            content,
        )
        normalized = []
        extra_names = set()
        for name, value in _top_level_assignments(content):
            if r"\relative" not in value:
                continue
            voice = _infer_extra_score_voice(name, available_voices)
            if voice is None:
                continue
            normalized_name = (
                f"{prefix}{voice}{_normalize_lilypond_identifier(part)}"
            )
            if normalized_name.casefold() in generated_names:
                raise ValueError(
                    f"Duplicate normalized LilyPond assignment {normalized_name!r} "
                    f"in {folder}"
                )
            generated_names.add(normalized_name.casefold())
            extra_names.add(name)
            music_names.add(name)
            value = value.strip()
            if language:
                opening = value.find("{")
                if opening >= 0:
                    if f'\\language "{language}"' not in value:
                        value = (
                            value[:opening + 1]
                            + f'\n\\language "{language}"\n'
                            + value[opening + 1:]
                        )
            music_assignments[normalized_name] = value
            normalized.append(f"{normalized_name} = {value}")
            if voice not in inferred_voices:
                inferred_voices.append(voice)
        if normalized:
            extra_source_changes[source] = _strip_local_formatting(
                "\n\n".join(normalized) + "\n"
            )
            if part and part_key not in {
                existing.casefold() for existing in inferred_parts
            }:
                inferred_parts.append(part)

            source_contents[source] = content

    if extra_source_changes:
        include_definitions, no_op_commands, required_include_commands = (
            _collect_include_definitions(
                source_contents, music_assignments, music_names
            )
        )
        for source, content in extra_source_changes.items():
            extra_source_changes[source] = _strip_no_op_commands(
                content, no_op_commands
            )
            extra_source_changes[source] = re.sub(
                r'(?m)(^[ \t]*\\language[ \t]+"[^"]+"[ \t]*\n)'
                r'(?:[ \t]*\n)*'
                r'[ \t]*\\language[ \t]+"[^"]+"[ \t]*(?:\n|$)',
                r'\1',
                extra_source_changes[source],
            )
        for definitions in include_definitions.values():
            for name, value in definitions.items():
                definitions[name] = _strip_no_op_commands(value, no_op_commands)

    if not conventional_embedded and not extra_source_changes:
        return None

    return EmbeddedScoreCleanup(
        changes,
        include_definitions,
        no_op_commands,
        required_include_commands,
        extra_source_changes,
        inferred_parts,
        inferred_voices,
    )


def _prepare_include_updates(
    include_root: Path,
    include_definitions: dict[str, dict[str, str]],
) -> dict[Path, str]:
    if not include_definitions:
        return {}
    if not include_root.is_dir():
        raise FileNotFoundError(f"LilyPond include directory not found: {include_root}")

    updates = {}
    for category, definitions in include_definitions.items():
        module_name = INCLUDE_MODULES.get(category)
        if module_name is None:
            raise ValueError(f"Unknown include category: {category}")
        module = include_root / module_name
        original = module.read_text(encoding="utf-8") if module.exists() else ""
        existing = dict(_top_level_assignments(original))
        additions = []
        for name, value in sorted(definitions.items()):
            if name in existing:
                if _canonicalize_lilypond(existing[name]) != _canonicalize_lilypond(value):
                    raise ValueError(
                        f"Command {name!r} already has a different definition "
                        f"in {module}; reconcile it before cleaning this source."
                    )
                continue
            additions.append(f"{name} = {value.strip()}")

        if additions:
            separator = "\n\n" if original.strip() else ""
            updates[module] = (
                original.rstrip()
                + separator
                + "\n\n".join(additions)
                + "\n"
            )
    return updates


def _validate_shared_include_commands(
    include_root: Path,
    commands: set[str],
    updates: dict[Path, str],
) -> None:
    for command in sorted(commands):
        category = SHARED_COMMAND_CATEGORIES[command]
        include_path = include_root / INCLUDE_MODULES[category]
        content = updates.get(include_path)
        if content is None:
            if not include_path.is_file():
                raise FileNotFoundError(
                    f"Shared command {command!r} requires include {include_path}"
                )
            content = include_path.read_text(encoding="utf-8")

        assignment = re.search(
            rf"(?m)^[ \t]*{re.escape(command)}[ \t]*=",
            content,
        )
        if assignment is None:
            raise ValueError(
                f"Shared include {include_path} does not define "
                f"referenced command {command!r}"
            )
        scheme_definition = SHARED_COMMAND_SCHEME_DEFINITIONS.get(command)
        if scheme_definition and scheme_definition not in content:
            raise ValueError(
                f"Shared include {include_path} lacks the implementation "
                f"required by {command!r}"
            )


def _canonicalize_lilypond(value: str) -> str:
    output = []
    in_string = False
    escaped = False
    pending_space = False
    for character in value.strip():
        if in_string:
            output.append(character)
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == '"':
                in_string = False
            continue
        if character == '"':
            if pending_space and output and output[-1] not in "{}":
                output.append(" ")
            pending_space = False
            in_string = True
            output.append(character)
        elif character.isspace():
            pending_space = True
        else:
            if (
                pending_space
                and output
                and output[-1] not in "{}"
                and character not in "{}"
            ):
                output.append(" ")
            pending_space = False
            output.append(character)
    return "".join(output)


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
    embedded: EmbeddedScoreCleanup | None = None,
) -> tuple[dict[str, object], bool, bool]:
    prefixes = list(dict.fromkeys(prefix for _, prefix, _ in voice_files))
    inferred_piece = prefixes[0] if prefixes else folder_name.split("_", 1)[-1]
    voices = list(dict.fromkeys(voice for _, _, voice in voice_files))
    metadata_changed = False
    if embedded:
        for voice in embedded.inferred_voices:
            if voice not in voices:
                voices.append(voice)
    row = connection.execute(
        f"SELECT {', '.join(METADATA_COLUMNS)} FROM pieces WHERE foldername = ?",
        (folder_name,),
    ).fetchall()
    if len(row) > 1:
        raise ValueError(f"Multiple pieces.sqlite entries found for {folder_name}")

    if row:
        metadata = _metadata_from_row(row[0])
        is_new_entry = False
        inferred_parts = embedded.inferred_parts if embedded else []
    else:
        if not interactive:
            raise RuntimeError(
                f"Kein pieces.sqlite-Eintrag für {folder_name}; "
                "zum Anlegen interaktiv ausführen."
            )
        inferred_parts = _infer_parts(voice_files, source_contents)
        if embedded:
            for part in embedded.inferred_parts:
                if part not in inferred_parts:
                    inferred_parts.append(part)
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
    if embedded:
        for part in embedded.inferred_parts:
            canonical_part = _normalize_lilypond_identifier(part)
            existing_parts = {
                _normalize_lilypond_identifier(existing)
                for existing in parts
            }
            if canonical_part.casefold() not in {
                existing.casefold() for existing in existing_parts
            }:
                parts.append(part)
                metadata_changed = True
    deduplicated_parts = []
    seen_parts = set()
    for part in parts:
        canonical_part = _normalize_lilypond_identifier(part)
        casefolded = canonical_part.casefold()
        redundant_suffix = any(
            casefolded.endswith(existing) or existing.endswith(casefolded)
            for existing in seen_parts
        )
        if casefolded not in seen_parts and not redundant_suffix:
            deduplicated_parts.append(part)
            seen_parts.add(casefolded)
    if deduplicated_parts != parts:
        metadata_changed = True
    parts = deduplicated_parts
    metadata["parts"] = parts or None
    if parts and embedded:
        parts_long = _parse_list(metadata.get("parts_long"))
        if len(parts_long) == 0:
            parts_long = parts.copy()
            metadata_changed = True
        elif len(parts_long) < len(parts):
            for part in parts[len(parts_long):]:
                parts_long.append(part)
            metadata_changed = True
        deduplicated_parts_long = []
        seen_parts_long = set()
        for part_long in parts_long:
            canonical_part = _normalize_lilypond_identifier(part_long)
            casefolded = canonical_part.casefold()
            redundant_suffix = any(
                casefolded.endswith(existing) or existing.endswith(casefolded)
                for existing in seen_parts_long
            )
            if casefolded not in seen_parts_long and not redundant_suffix:
                deduplicated_parts_long.append(part_long)
                seen_parts_long.add(casefolded)
        if deduplicated_parts_long != parts_long:
            parts_long = deduplicated_parts_long
            metadata_changed = True
        metadata["parts_long"] = parts_long

    if embedded:
        for column, default in (
            ("instrumentname", "Bassklarinette"),
            ("padding", "3"),
            ("basicdistance", "2"),
        ):
            mapping = _safe_mapping(metadata.get(column))
            changed_mapping = False
            for voice in embedded.inferred_voices:
                if not mapping.get(voice, "").strip():
                    mapping[voice] = (
                        default if voice.casefold() == "bass" else voice
                    )
                    changed_mapping = True
            if changed_mapping:
                metadata[column] = mapping
                metadata_changed = True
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
    return metadata, is_new_entry or metadata_changed or changed, is_new_entry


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
        embedded = _embedded_score_sources(folder, voice_files)
        if not voice_files and embedded is None:
            if cleanup is not None:
                raise ValueError(f"No recognized voice .ly files found in {folder}")
            continue
        if cleanup is None and embedded is None:
            continue
        if cleanup is None:
            cleanup = _prepare_legacy_voice_files
        source_contents = embedded.source_contents if embedded else None
        include_root = lilypond_root.parent / "+includes"
        include_updates = (
            _prepare_include_updates(
                include_root,
                embedded.include_definitions,
            )
            if embedded
            else {}
        )
        if embedded:
            _validate_shared_include_commands(
                include_root,
                embedded.required_include_commands,
                include_updates,
            )
        metadata, save_metadata, is_new_entry = _piece_metadata(
            connection,
            foldername,
            voice_files,
            interactive,
            prompt,
            source_contents,
            embedded,
        )
        if embedded:
            changes = [
                (source, source, content)
                for source, content in embedded.source_contents.items()
                if source not in embedded.extra_source_changes
            ]
        else:
            changes = cleanup(
                folder, metadata, interactive, prompt, source_contents
            )
        if save_metadata:
            _save_metadata(connection, foldername, metadata, insert=is_new_entry)
        for include_path, content in include_updates.items():
            include_path.write_text(content, encoding="utf-8")
            changed_files.append(include_path)
        for source, destination, content in changes:
            if content != source.read_text(encoding="utf-8"):
                source.write_text(content, encoding="utf-8")
            if destination != source:
                source.rename(destination)
            changed_files.append(destination)
        if embedded:
            for source, content in embedded.extra_source_changes.items():
                if content != source.read_text(encoding="utf-8"):
                    source.write_text(content, encoding="utf-8")
                    changed_files.append(source)
    return changed_files
