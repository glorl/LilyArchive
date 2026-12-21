import json
import re
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY_ROOT / "+source"))

from lilyfunctions import parse_lilypond_assignments
from lilypond_cleaner import (
    INCLUDE_MODULES,
    _classify_command_definition,
    _embedded_score_sources,
    _is_reusable_command_definition,
    clean_lilypond_sources,
)


class LilyPondCleanerTest(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.execute(
            """
            CREATE TABLE pieces (
                foldername TEXT,
                title TEXT,
                subtitle TEXT,
                composer TEXT,
                parts TEXT,
                parts_long TEXT,
                instrumentname TEXT,
                padding TEXT,
                basicdistance TEXT,
                piece_type TEXT
            )
            """
        )

    def tearDown(self):
        self.connection.close()

    def add_piece(self, parts=None):
        self.connection.execute(
            """
            INSERT INTO pieces VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "Haydn_Introduktion",
                "Introduktion",
                None,
                "Haydn",
                json.dumps(parts),
                json.dumps(parts) if parts else None,
                json.dumps({"Eins": "Klarinette 1"}),
                json.dumps({"Eins": "3.2"}),
                json.dumps({"Eins": "2"}),
                "bookpart",
            ),
        )
        self.connection.commit()

    def make_source(self, root, contents):
        folder = root / "Haydn_Introduktion"
        notes_folder = folder / "Handschriftl"
        notes_folder.mkdir(parents=True)
        (notes_folder / "notes.pdf").write_bytes(b"notes")
        (folder / "Introduktion_eins.ly").write_text(contents, encoding="utf-8")
        return folder, notes_folder

    def test_uses_database_parts_and_leaves_notes_subfolder_untouched(self):
        self.add_piece()
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            folder, notes_folder = self.make_source(
                root,
                "IntroduktionEinsInstrumental = { \\new Voice \\relative c' {\nc4\n} }\n",
            )

            changed_files = clean_lilypond_sources(
                ["Haydn_Introduktion"],
                root,
                self.connection,
                input_fn=lambda _prompt: self.fail("Complete metadata must not prompt"),
                interactive=True,
            )

            normalized_file = folder / "Introduktion_Eins.ly"
            self.assertEqual(changed_files, [normalized_file])
            normalized_content = normalized_file.read_text(encoding="utf-8")
            self.assertIn("IntroduktionEins = { \\new Voice", normalized_content)
            self.assertNotIn("IntroduktionEinsInstrumental", normalized_content)
            self.assertEqual(
                parse_lilypond_assignments(folder)["IntroduktionEins"],
                "{ \\new Voice \\relative c' {\nc4\n} }",
            )
            self.assertTrue((notes_folder / "notes.pdf").is_file())
            self.assertEqual(
                clean_lilypond_sources(
                    ["Haydn_Introduktion"], root, self.connection, interactive=False
                ),
                [],
            )

    def test_does_not_repeat_piece_name_as_a_legacy_part(self):
        self.add_piece(["Introduktion"])
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            folder, _ = self.make_source(
                root,
                "IntroduktionEinsInstrumental = { \\new Voice \\relative c' { c4 } }\n",
            )

            clean_lilypond_sources(
                ["Haydn_Introduktion"], root, self.connection, interactive=False
            )

            self.assertIn(
                "IntroduktionEins",
                parse_lilypond_assignments(folder),
            )
            self.assertNotIn(
                "IntroduktionEinsIntroduktion",
                parse_lilypond_assignments(folder),
            )

    def test_appends_database_part_and_wraps_each_assignment(self):
        self.add_piece(["Instrumental", "Vocal"])
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            folder, _ = self.make_source(
                root,
                "IntroduktionEinsInstrumental = \\new Voice \\relative c' { c4 }\n"
                "IntroduktionEinsVocal = \\new Voice \\relative c' { d4 }\n",
            )

            clean_lilypond_sources(
                ["Haydn_Introduktion"], root, self.connection, interactive=False
            )

            assignments = parse_lilypond_assignments(folder)
            self.assertEqual(
                set(assignments), {"IntroduktionEinsInstrumental", "IntroduktionEinsVocal"}
            )
            self.assertTrue(all(block.startswith("{ \\new Voice") for block in assignments.values()))

    def test_prompts_and_inserts_metadata_when_database_entry_is_missing(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            folder, _ = self.make_source(
                root,
                "IntroduktionEinsVocal = \\new Voice \\relative c' { c4 }\n",
            )
            answers = iter(["", "", "", "", "", "Klarinette 1", "", "", ""])

            clean_lilypond_sources(
                ["Haydn_Introduktion"],
                root,
                self.connection,
                input_fn=lambda _prompt: next(answers),
                interactive=True,
            )

            row = self.connection.execute(
                "SELECT parts, instrumentname, padding, basicdistance FROM pieces "
                "WHERE foldername = ?",
                ("Haydn_Introduktion",),
            ).fetchone()
            self.assertEqual(json.loads(row[0]), ["Vocal"])
            self.assertEqual(json.loads(row[1]), {"Eins": "Klarinette 1"})
            self.assertEqual(json.loads(row[2]), {"Eins": "3.2"})
            self.assertEqual(json.loads(row[3]), {"Eins": "2"})
            self.assertIn(
                "IntroduktionEinsVocal",
                parse_lilypond_assignments(folder),
            )

    def test_missing_entry_requires_interactive_metadata(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            self.make_source(
                root,
                "IntroduktionEins = \\new Voice \\relative c' { c4 }\n",
            )

            with self.assertRaisesRegex(RuntimeError, "Kein pieces.sqlite-Eintrag"):
                clean_lilypond_sources(
                    ["Haydn_Introduktion"],
                    root,
                    self.connection,
                    interactive=False,
                )

    def test_prompts_only_for_missing_required_metadata(self):
        self.add_piece()
        self.connection.execute(
            "UPDATE pieces SET title = NULL, composer = NULL, parts = ?, parts_long = NULL "
            "WHERE foldername = ?",
            (json.dumps(["Solo"]), "Haydn_Introduktion"),
        )
        self.connection.commit()
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            folder, _ = self.make_source(
                root,
                "IntroduktionEins = { \\new Voice \\relative c' { c4 } }\n",
            )
            answers = iter(["Korrigierter Titel", "Haydn neu", "Solo part"])

            clean_lilypond_sources(
                ["Haydn_Introduktion"],
                root,
                self.connection,
                input_fn=lambda _prompt: next(answers),
                interactive=True,
            )

            row = self.connection.execute(
                "SELECT title, composer, parts_long FROM pieces WHERE foldername = ?",
                ("Haydn_Introduktion",),
            ).fetchone()
            self.assertEqual(row, ("Korrigierter Titel", "Haydn neu", json.dumps(["Solo part"])))
            self.assertIn(
                "IntroduktionEinsSolo",
                parse_lilypond_assignments(folder),
            )

    def test_null_parts_with_multiple_piece_prefixes_raise_actionable_error(self):
        self.add_piece()
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            folder, _ = self.make_source(
                root,
                "IntroduktionEins = \\new Voice \\relative c' { c4 }\n",
            )
            (folder / "Andere_Eins.ly").write_text(
                "AndereEins = \\new Voice \\relative c' { d4 }\n",
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "parts ist leer.*mehrere Stücke"):
                clean_lilypond_sources(
                    ["Haydn_Introduktion"],
                    root,
                    self.connection,
                    interactive=False,
                )

    def test_redundant_piece_part_does_not_hide_multiple_piece_prefixes(self):
        self.add_piece(["Introduktion"])
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            folder, _ = self.make_source(
                root,
                "IntroduktionEins = \\new Voice \\relative c' { c4 }\n",
            )
            (folder / "Andere_Eins.ly").write_text(
                "AndereEins = \\new Voice \\relative c' { d4 }\n",
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "parts ist leer.*mehrere Stücke"):
                clean_lilypond_sources(
                    ["Haydn_Introduktion"],
                    root,
                    self.connection,
                    interactive=False,
                )

    def test_null_parts_with_unmatched_assignment_raise_actionable_error(self):
        self.add_piece()
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            self.make_source(
                root,
                "AnderesStueckEins = \\new Voice \\relative c' { c4 }\n",
            )

            with self.assertRaisesRegex(ValueError, "passt nicht zu IntroduktionEins"):
                clean_lilypond_sources(
                    ["Haydn_Introduktion"],
                    root,
                    self.connection,
                    interactive=False,
                )

    def test_does_not_change_folders_without_a_registered_profile(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            folder = root / "Other_Piece"
            folder.mkdir()
            source = folder / "Piece_eins.ly"
            source.write_text("PieceEins = c'4\n", encoding="utf-8")

            self.assertEqual(
                clean_lilypond_sources(
                    ["Other_Piece"], root, self.connection, interactive=False
                ),
                [],
            )
            self.assertTrue(source.exists())
            self.assertEqual(source.read_text(encoding="utf-8"), "PieceEins = c'4\n")

    def test_legacy_markup_commands_match_their_include_categories(self):
        include_categories = {}
        include_root = REPOSITORY_ROOT / "+includes"
        for category, filename in INCLUDE_MODULES.items():
            contents = (include_root / filename).read_text(encoding="utf-8")
            for name in re.findall(r"(?m)^([A-Za-z_][A-Za-z0-9_]*)[ \t]*=", contents):
                include_categories[name] = category

        legacy_source = (
            REPOSITORY_ROOT
            / "+lilypond/Bach_Weihnachtsoratorium/old_Weihnachtsoratorium_Eins.ly"
        ).read_text(encoding="utf-8")
        legacy_definitions = re.findall(
            r"(?m)^([A-Za-z_][A-Za-z0-9_]*)[ \t]*=[ \t]*(.+)$",
            legacy_source,
        )
        classified = {
            name: _classify_command_definition(name, value)
            for name, value in legacy_definitions
            if _is_reusable_command_definition(value)
        }

        self.assertGreater(len(classified), 30)
        self.assertEqual(
            classified,
            {name: include_categories[name] for name in classified},
        )
        self.assertEqual(include_categories["sec"], "expressive")

    def test_empty_legacy_commands_are_removed_without_changing_music(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            folder = Path(temporary_directory)
            source = folder / "Piece_Eins.ly"
            source.write_text(
                "\\version \"2.24.1\"\n"
                "\\paper { }\n"
                "\\layout { }\n"
                "mBreak = { }\n"
                "PieceEinsViolin = { \\relative c' { c4 \\mBreak } }\n"
                "\\bookpart { \\score { \\new Staff { \\PieceEinsViolin } } }\n",
                encoding="utf-8",
            )

            cleanup = _embedded_score_sources(
                folder,
                [(source, "Piece", "Eins")],
            )

            if cleanup is None:
                self.fail("Embedded score format was not detected")
            self.assertEqual(cleanup.no_op_commands, {"mBreak"})
            self.assertEqual(cleanup.include_definitions, {})
            self.assertNotIn("\\mBreak", cleanup.source_contents[source])
            self.assertIn("c4", cleanup.source_contents[source])

    def test_adds_numbered_promenade_source_to_existing_mussorgsky_metadata(self):
        self.connection.execute(
            """
            INSERT INTO pieces VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "Mussorgsky_Pictures",
                "Pictures at an Exhibition",
                None,
                "Modest Mussorgsky",
                json.dumps(["Castello"]),
                json.dumps(["Il vechio castello"]),
                json.dumps({"Eins": "Klarinette 1", "Zwei": "Klarinette 2"}),
                json.dumps({"Eins": "3", "Zwei": "3"}),
                json.dumps({"Eins": "2", "Zwei": "2"}),
                "bookpart",
            ),
        )
        self.connection.commit()
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            folder = root / "+lilypond" / "Mussorgsky_Pictures"
            folder.mkdir(parents=True)
            (folder / "Pictures_Eins.ly").write_text(
                "PicturesEinsCastello = { \\relative c' { c4 } }\n",
                encoding="utf-8",
            )
            (folder / "Pictures_Zwei.ly").write_text(
                "PicturesZweiCastello = { \\relative c' { d4 } }\n",
                encoding="utf-8",
            )
            (folder / "05_Promenade.ly").write_text(
                '\\version "2.24.1"\n'
                '\\language "deutsch"\n'
                '\\paper { }\n'
                '\\header { title = "Promenade" }\n'
                "clarinet_I = { \\relative c'' { c4 } }\n"
                "clarinet_II = { \\relative c'' { d4 } }\n"
                'clarinet_bass = { \\relative c { e4 } }\n',
                encoding="utf-8",
            )
            (folder / "06_Tuileries.ly").write_text(
                '\\language "deutsch"\n'
                '\\paper { }\n'
                '\\header { title = "III Tuileries" }\n'
                "PicturesEinsIII Tuileries = { \\relative c'' { c4 } }\n"
                "PicturesZweiIII Tuileries = { \\relative c'' { d4 } }\n",
                encoding="utf-8",
            )

            changed_files = clean_lilypond_sources(
                ["Mussorgsky_Pictures"],
                root / "+lilypond",
                self.connection,
                interactive=False,
            )

            self.assertIn(folder / "05_Promenade.ly", changed_files)
            assignments = parse_lilypond_assignments(folder)
            self.assertEqual(
                set(assignments),
                {
                    "PicturesEinsCastello",
                    "PicturesZweiCastello",
                    "PicturesEinsPromenade",
                    "PicturesZweiPromenade",
                    "PicturesBassPromenade",
                    "PicturesEinsIIITuileries",
                    "PicturesZweiIIITuileries",
                },
            )
            row = self.connection.execute(
                "SELECT parts, parts_long, instrumentname FROM pieces "
                "WHERE foldername = ?",
                ("Mussorgsky_Pictures",),
            ).fetchone()
            self.assertEqual(
                json.loads(row[0]),
                ["Castello", "Promenade", "III Tuileries"],
            )
            self.assertEqual(
                json.loads(row[1]),
                ["Il vechio castello", "Promenade", "III Tuileries"],
            )
            self.assertIn("Bass", json.loads(row[2]))

    def test_removes_embedded_score_format_and_standardizes_music_assignments(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            lilypond_root = root / "+lilypond"
            folder = lilypond_root / "Mussorgsky_Pictures"
            folder.mkdir(parents=True)
            include_root = root / "+includes"
            include_root.mkdir()
            for filename in ("rhythmark.ly", "scoop.ly", "scoop-monti.ly"):
                (include_root / filename).write_text(
                    (REPOSITORY_ROOT / "+includes" / filename).read_text(
                        encoding="utf-8"
                    ),
                    encoding="utf-8",
                )
            prefix = (
                '\\version "2.24.1"\n'
                '\\language "deutsch"\n'
                '\\paper { top-margin = 10\\mm }\n'
                '\\header { title = "Old title" }\n'
                '\\layout { \\context { \\Staff \\RemoveAllEmptyStaves } }\n'
                'mBreak = { \\break }\n'
                'pBreak = { \\pageBreak }\n'
                'pCresc = _\\markup { \\dynamic p \\italic "cresc." }\n'
                'pocoRit = ^\\markup { \\italic "poco rit." }\n'
                'sec = ^\\markup { \\italic {"sec."} }\n'
                'solo = ^\\markup { "Solo" }\n'
                'expressiveMark = ^\\markup { \\italic "con dolore" }\n'
                'tripletMark = { \\tuplet 3/2 { c8 c8 c8 } }\n'
            )
            prefix += "".join(
                (REPOSITORY_ROOT / "+includes" / filename).read_text(
                    encoding="utf-8"
                )
                + "\n"
                for filename in ("rhythmark.ly", "scoop.ly", "scoop-monti.ly")
            )
            (folder / "Pictures_Eins.ly").write_text(
                prefix
                + "clarinet_I = {\n"
                + "  \\set Score.rehearsalMarkFormatter = #format-mark-box-numbers\n"
                + "  \\accidentalStyle Score.modern-cautionary\n"
                + "  \\compressEmptyMeasures\n"
                + "  \\override MultiMeasureRest.staff-position = #-6\n"
                + "  \\revert MultiMeasureRest.staff-position\n"
                + "  \\stemUp\n"
                + "  \\voiceTwo\n"
                + "  \\hideNotes \\mark #21 \\grace c16 \\unHideNotes\n"
                + "  \\relative c' { h4\\pCresc \\mBreak \\pocoRit \\solo "
                + "\\expressiveMark \\tripletMark \\scoop c'4 "
                + "\\scoopMonti d'4 \\ternaer } }\n",
                encoding="utf-8",
            )
            (folder / "Pictures_Zwei.ly").write_text(
                prefix
                + "clarinet_II = { \\relative c' { d4 } }\n"
                + "clarinet_bass = { \\relative c { e4 } }\n"
                + "saxophone_alto = { \\relative c' { f4 } }\n"
                + "\\bookpart { \\score { \\new Staff { \\clarinet_I \\clarinet_II } } }\n"
                + "\\bookpart { \\score { \\new Staff { \\clarinet_bass } } }\n"
                + "\\bookpart { \\score { \\new Staff { \\saxophone_alto } } }\n",
                encoding="utf-8",
            )
            answers = iter(
                [
                    "",
                    "",
                    "Il vecchio castello",
                    "Modest Mussorgsky",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                ]
            )

            changed_files = clean_lilypond_sources(
                ["Mussorgsky_Pictures"],
                lilypond_root,
                self.connection,
                input_fn=lambda _prompt: next(answers),
                interactive=True,
            )

            self.assertEqual(
                {
                    path.name
                    for path in changed_files
                    if path.parent == folder
                },
                {"Pictures_Eins.ly", "Pictures_Zwei.ly"},
            )
            assignments = parse_lilypond_assignments(folder)
            self.assertEqual(
                set(assignments),
                {
                    "PicturesEinsClarinetI",
                    "PicturesZweiClarinetII",
                    "PicturesZweiClarinetBass",
                    "PicturesZweiSaxophoneAlto",
                },
            )
            updated_includes = {
                path.name: path.read_text(encoding="utf-8")
                for path in changed_files
                if path.parent == include_root
            }
            self.assertEqual(
                set(updated_includes),
                {
                    "breaks.ly",
                    "dynamics.ly",
                    "expressive-markups.ly",
                    "rhythmark.ly",
                    "tempo-markups.ly",
                },
            )
            self.assertIn("mBreak =", updated_includes["breaks.ly"])
            self.assertIn("pBreak =", updated_includes["breaks.ly"])
            self.assertIn("pCresc =", updated_includes["dynamics.ly"])
            self.assertIn("solo =", updated_includes["expressive-markups.ly"])
            self.assertIn("sec =", updated_includes["expressive-markups.ly"])
            self.assertIn("expressiveMark =", updated_includes["expressive-markups.ly"])
            self.assertIn("tripletMark =", updated_includes["rhythmark.ly"])
            self.assertIn("pocoRit =", updated_includes["tempo-markups.ly"])
            self.assertNotIn("sec =", updated_includes["tempo-markups.ly"])
            cleaned_sources = "\n".join(
                source.read_text(encoding="utf-8") for source in folder.glob("*.ly")
            )
            for format_command in (
                "\\paper",
                "\\header",
                "\\layout",
                "\\bookpart",
                "mBreak =",
                "pCresc =",
                "rehearsalMarkFormatter",
                "accidentalStyle",
                "compressEmptyMeasures",
                "\\override",
                "\\revert",
                "\\stemUp",
                "\\voiceTwo",
                "\\hideNotes",
                "\\unHideNotes",
                "\\grace c16",
                "pocoRit =",
                "sec =",
                "solo =",
                "expressiveMark =",
                "tripletMark =",
                "scoop-stencil",
                "scoopMonti =",
                "scoop-monti-stencil",
                "ternaer =",
            ):
                self.assertNotIn(format_command, cleaned_sources)
            self.assertIn('\\language "deutsch"', cleaned_sources)
            self.assertIn("\\mark #21", cleaned_sources)
            self.assertIn("\\pCresc", cleaned_sources)
            self.assertIn("\\mBreak", cleaned_sources)
            self.assertIn("\\scoop", cleaned_sources)
            self.assertIn("\\scoopMonti", cleaned_sources)
            self.assertIn("\\ternaer", cleaned_sources)
            self.assertEqual(
                clean_lilypond_sources(
                    ["Mussorgsky_Pictures"],
                    lilypond_root,
                    self.connection,
                    interactive=False,
                ),
                [],
            )


if __name__ == "__main__":
    unittest.main()
