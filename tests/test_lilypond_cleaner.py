import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY_ROOT / "+source"))

from lilyfunctions import parse_lilypond_assignments
from lilypond_cleaner import clean_lilypond_sources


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

    def test_removes_embedded_score_format_and_standardizes_music_assignments(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            folder = root / "Mussorgsky_Pictures"
            folder.mkdir()
            prefix = (
                '\\version "2.24.1"\n'
                '\\language "deutsch"\n'
                '\\paper { top-margin = 10\\mm }\n'
                '\\header { title = "Old title" }\n'
                '\\layout { \\context { \\Staff \\RemoveAllEmptyStaves } }\n'
                'mBreak = { \\break }\n'
                'pCresc = _\\markup { \\dynamic p \\italic "cresc." }\n'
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
                + "  \\relative c' { h4\\pCresc \\mBreak } }\n",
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
                root,
                self.connection,
                input_fn=lambda _prompt: next(answers),
                interactive=True,
            )

            self.assertEqual(
                {path.name for path in changed_files},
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
            ):
                self.assertNotIn(format_command, cleaned_sources)
            self.assertIn('\\language "deutsch"', cleaned_sources)
            self.assertIn("\\mark #21", cleaned_sources)
            self.assertIn("\\pCresc", cleaned_sources)
            self.assertIn("\\mBreak", cleaned_sources)
            self.assertEqual(
                clean_lilypond_sources(
                    ["Mussorgsky_Pictures"],
                    root,
                    self.connection,
                    interactive=False,
                ),
                [],
            )


if __name__ == "__main__":
    unittest.main()
