import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY_ROOT / "+source"))

from omr_to_lilypond import (
    cleanup_generated_lilypond,
    convert_image_to_musicxml,
    main,
    move_to_archive,
    resolve_input_path,
)


class OmrToLilyPondTest(unittest.TestCase):
    def test_resolve_input_requires_supported_existing_file(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            scan_dir = Path(temporary_directory)
            mxl = scan_dir / "score.mxl"
            mxl.write_bytes(b"MXL")

            self.assertEqual(resolve_input_path(scan_dir, "score.mxl"), mxl)
            with self.assertRaises(ValueError):
                resolve_input_path(scan_dir, "score.docx")
            with self.assertRaises(FileNotFoundError):
                resolve_input_path(scan_dir, "missing.mxl")

    def test_resolve_input_accepts_image_and_pdf_files(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            scan_dir = Path(temporary_directory)
            for filename in ("score.png", "score.pdf", "score.tiff"):
                source = scan_dir / filename
                source.write_bytes(b"score")
                self.assertEqual(resolve_input_path(scan_dir, filename), source)

            with self.assertRaises(ValueError):
                resolve_input_path(scan_dir, "score.docx")

    def test_audiveris_exports_one_musicxml_file(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            output_dir = root / "output"
            output_dir.mkdir()
            image_path = root / "score.png"
            image_path.write_bytes(b"image")
            musicxml_path = output_dir / "score" / "score.mxl"
            musicxml_path.parent.mkdir()
            musicxml_path.write_bytes(b"MXL")

            with (
                patch("omr_to_lilypond.shutil.which", return_value="/usr/bin/audiveris"),
                patch(
                    "omr_to_lilypond.subprocess.run",
                    return_value=SimpleNamespace(returncode=0, stdout="", stderr=""),
                ) as run,
            ):
                result = convert_image_to_musicxml(image_path, output_dir)

            self.assertEqual(result, musicxml_path)
            self.assertEqual(
                run.call_args.args[0],
                [
                    "/usr/bin/audiveris",
                    "-batch",
                    "-export",
                    "-output",
                    str(output_dir),
                    str(image_path),
                ],
            )

    def test_audiveris_requires_a_single_exported_score(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            image_path = root / "score.png"
            image_path.write_bytes(b"image")
            (root / "one.mxl").write_bytes(b"MXL")
            (root / "two.mxl").write_bytes(b"MXL")

            with (
                patch("omr_to_lilypond.shutil.which", return_value="/usr/bin/audiveris"),
                patch(
                    "omr_to_lilypond.subprocess.run",
                    return_value=SimpleNamespace(returncode=0, stdout="", stderr=""),
                ),
            ):
                with self.assertRaisesRegex(RuntimeError, "multiple scores"):
                    convert_image_to_musicxml(image_path, root)

    def test_audiveris_missing_installation_is_reported(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            image_path = Path(temporary_directory) / "score.png"
            image_path.write_bytes(b"image")

            with patch("omr_to_lilypond.shutil.which", return_value=None):
                with self.assertRaisesRegex(RuntimeError, "Audiveris"):
                    convert_image_to_musicxml(image_path, Path(temporary_directory))

    def test_main_converts_image_through_a_temporary_musicxml_export(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            scan_dir = Path(temporary_directory)
            image_path = scan_dir / "score.png"
            image_path.write_bytes(b"image")
            musicxml_output_dirs = []

            def export_musicxml(command, **_kwargs):
                output_dir = Path(command[command.index("-output") + 1])
                musicxml_output_dirs.append(output_dir)
                musicxml_path = output_dir / "score" / "score.mxl"
                musicxml_path.parent.mkdir()
                musicxml_path.write_bytes(b"MXL")
                return SimpleNamespace(returncode=0, stdout="", stderr="")

            def write_lilypond(_musicxml_path, lilypond_path):
                lilypond_path.write_text("c4\n", encoding="utf-8")

            with (
                patch("omr_to_lilypond.shutil.which", return_value="/usr/bin/audiveris"),
                patch("omr_to_lilypond.subprocess.run", side_effect=export_musicxml),
                patch("omr_to_lilypond.convert_musicxml", side_effect=write_lilypond),
            ):
                result = main([str(scan_dir), "score.png", "--no-move"])

            self.assertEqual(result, 0)
            self.assertEqual(
                (scan_dir / "score.ly").read_text(encoding="utf-8"),
                "c4\n",
            )
            self.assertEqual(len(musicxml_output_dirs), 1)
            self.assertFalse(musicxml_output_dirs[0].exists())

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
