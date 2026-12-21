import sys
import tempfile
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY_ROOT / "+source"))

from omr_to_lilypond import (
    cleanup_generated_lilypond,
    move_to_archive,
    resolve_mxl_path,
)


class OmrToLilyPondTest(unittest.TestCase):
    def test_resolve_mxl_requires_existing_supported_file(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            scan_dir = Path(temporary_directory)
            mxl = scan_dir / "score.mxl"
            mxl.write_bytes(b"MXL")

            self.assertEqual(resolve_mxl_path(scan_dir, "score.mxl"), mxl)
            with self.assertRaises(ValueError):
                resolve_mxl_path(scan_dir, "score.pdf")
            with self.assertRaises(FileNotFoundError):
                resolve_mxl_path(scan_dir, "missing.mxl")

    def test_cleanup_removes_only_generated_stem_commands(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            ly_file = Path(temporary_directory) / "score.ly"
            ly_file.write_text(
                '\\stemUp\nc4\n\\stemDown\nd4\n',
                encoding="utf-8",
            )

            cleanup_generated_lilypond(ly_file)

            self.assertEqual(
                ly_file.read_text(encoding="utf-8"),
                'c4\nd4\n',
            )

    def test_move_to_archive_uses_composer_and_title(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            ly_file = root / "score.ly"
            ly_file.write_text("music", encoding="utf-8")

            destination = move_to_archive(
                ly_file,
                root / "+lilypond",
                "Bach",
                "CelloSuite",
                "CelloSuite_Bass.ly",
            )

            self.assertEqual(
                destination,
                root / "+lilypond" / "Bach_CelloSuite" / "CelloSuite_Bass.ly",
            )
            self.assertTrue(destination.is_file())
            self.assertFalse(ly_file.exists())


if __name__ == "__main__":
    unittest.main()
