import sys
import tempfile
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY_ROOT / "+source"))

from lilyfunctions import parse_lilypond_assignments
from lilypond_cleaner import clean_lilypond_sources


class LilyPondCleanerTest(unittest.TestCase):
    def test_normalizes_legacy_voice_file_and_ignores_nested_notes_folder(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            lilypond_root = Path(temporary_directory)
            folder = lilypond_root / "Haydn_Introduktion"
            notes_folder = folder / "Handschriftl"
            notes_folder.mkdir(parents=True)
            (notes_folder / "notes.pdf").write_bytes(b"notes")
            (folder / "Introduktion_eins.ly").write_text(
                "IntroduktionEins = \\new Voice \\relative c' {\nc4\n}\n",
                encoding="utf-8",
            )

            changed_files = clean_lilypond_sources(
                ["Haydn_Introduktion"], lilypond_root
            )

            normalized_file = folder / "Introduktion_Eins.ly"
            self.assertEqual(changed_files, [normalized_file])
            normalized_content = normalized_file.read_text(encoding="utf-8")
            self.assertIn("IntroduktionEinsInstrumental = { \\new Voice", normalized_content)
            self.assertTrue(normalized_content.rstrip().endswith("}"))
            self.assertEqual(
                parse_lilypond_assignments(folder)["IntroduktionEinsInstrumental"],
                "{ \\new Voice \\relative c' {\nc4\n} }",
            )
            self.assertTrue((notes_folder / "notes.pdf").is_file())
            self.assertEqual(
                clean_lilypond_sources(["Haydn_Introduktion"], lilypond_root), []
            )

    def test_does_not_change_folders_without_a_registered_profile(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            lilypond_root = Path(temporary_directory)
            folder = lilypond_root / "Other_Piece"
            folder.mkdir()
            source = folder / "Piece_eins.ly"
            source.write_text("PieceEins = c'4\n", encoding="utf-8")

            self.assertEqual(clean_lilypond_sources(["Other_Piece"], lilypond_root), [])
            self.assertTrue(source.exists())
            self.assertEqual(source.read_text(encoding="utf-8"), "PieceEins = c'4\n")


if __name__ == "__main__":
    unittest.main()
