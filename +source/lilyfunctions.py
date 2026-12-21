import re
from pathlib import Path


def normalize_lilypond_identifier(value):
    words = re.findall(r"[A-Za-z0-9]+", str(value), flags=re.UNICODE)
    if not words:
        raise ValueError(f"Cannot normalize LilyPond identifier from {value!r}")
    identifier = "".join(
        word if word.isdigit() or word[0].isdigit()
        else word[0].upper() + word[1:]
        for word in words
    )
    if identifier[0].isdigit():
        identifier = "_" + identifier
    return identifier

def parse_lilypond_assignments(file_path):
# return all lilypond commands from a given folder
# open point list
# - merge all commands
# - indent lines so that it is more clean in the bookpart.lytex

    lilyfiles = sorted(path for path in Path(file_path).glob("*.ly") if path.is_file())
    assignments = {}

    for lilyfile in lilyfiles:
        content = lilyfile.read_text(encoding="utf-8")

        assignment_line = re.compile(r"(?m)^[ \t]*[A-Za-z_][A-Za-z0-9_]*[ \t]*=")
        i = 0
        length = len(content)

        while i < length:
            # Suche nach einer möglichen Zuweisung: name = {
            if content[i].isalpha() or content[i] == '_':
                start_name = i
                while i < length and (content[i].isalnum() or content[i] == '_'):
                    i += 1
                name = content[start_name:i].strip()

                # Überspringe Whitespaces
                while i < length and content[i].isspace():
                    i += 1

                if i < length and content[i] == '=':
                    i += 1  # überspringe '='

                    while i < length and content[i].isspace():
                        i += 1

                    # Sammle alles bis zur öffnenden Klammer {
                    start_block = i
                    next_assignment = assignment_line.search(content, start_block)
                    next_brace = content.find('{', start_block)
                    if next_assignment and (
                        next_brace == -1 or next_assignment.start() < next_brace
                    ):
                        i = next_assignment.start()
                        continue

                    while i < length and content[i] != '{':
                        i += 1

                    if i < length and content[i] == '{':
                        brace_count = 1
                        block_start = start_block  # Beginne von vor der {
                        i += 1
                        while i < length and brace_count > 0:
                            if content[i] == '{':
                                brace_count += 1
                            elif content[i] == '}':
                                brace_count -= 1
                            i += 1

                        block_end = i
                        block = content[block_start:block_end]
                        assignments[name] = block
            else:
                i += 1

    return assignments


def lilypond_include_directives(include_dir):
    include_files = sorted(Path(include_dir).glob("*.ly"))
    return "".join(
        f'    \\include "{include_file.resolve()}"\n'
        for include_file in include_files
    )


def replace_pattern(arg_rep,arg_string):
    arg_rep = dict((re.escape(k), v) for k, v in arg_rep.items())
    out_pattern = re.compile("|".join(arg_rep.keys()))
    out_string = out_pattern.sub(lambda m: arg_rep[re.escape(m.group(0))], arg_string)
    return arg_rep, out_pattern, out_string

'''
def filter_pieces(pieces, criteria):
    return [
        piece for piece in pieces
        if all(getattr(piece, key) == value for key, value in criteria.items())
    ]
'''

def filter_pieces(pieces, criteria):
    result = []
    for piece in pieces:
        match = True
        for key, value in criteria.items():
            attr = getattr(piece, key)

            # Prüfen, ob das Kriterium eine Menge/Liste/Tuple ist
            if isinstance(value, (list, set, tuple)):
                if attr not in value:
                    match = False
                    break
            else:
                if attr != value:
                    match = False
                    break

        if match:
            result.append(piece)
    return result

def voice_count(voice):
    if isinstance(voice, (list, tuple, set)):
        return len(voice), voice
    else:
        # Strings und sonstige Nicht-Container zählen als 1 Eintrag
        return 1, [voice]
