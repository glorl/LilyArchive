import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


class VoiceGeneratorIncludesTest(unittest.TestCase):
    def run_command(self, command, cwd):
        result = subprocess.run(
            command,
            cwd=cwd,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(
            result.returncode,
            0,
            f"Command failed: {' '.join(command)}\n{result.stdout}\n{result.stderr}",
        )

    def test_includes_all_shared_files_in_ellington_voice_book(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            test_root = Path(temporary_directory)
            for source_file in (
                "+source/voicegen.py",
                "+source/lilyfunctions.py",
                "+source/lilypond_cleaner.py",
                "+voices/pieces.sqlite",
            ):
                destination = test_root / source_file
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(REPOSITORY_ROOT / source_file, destination)

            shutil.copytree(REPOSITORY_ROOT / "+templates", test_root / "+templates")
            shutil.copytree(REPOSITORY_ROOT / "+includes", test_root / "+includes")
            source_folders = {}
            for folder_name in ("Patscheck_Ellington", "Patscheck_GlennMillerStory"):
                source_folder = test_root / "+lilypond" / folder_name
                source_folder.mkdir(parents=True)
                source_folders[folder_name] = source_folder
                for source_file in (REPOSITORY_ROOT / "+lilypond" / folder_name).glob("*.ly"):
                    shutil.copy2(source_file, source_folder / source_file.name)

            extra_include = test_root / "+includes/custom_commands.ly"
            extra_include.write_text("customCommand = { c'4 }\n", encoding="utf-8")
            (test_root / "+includes/ignored.txt").write_text("not LilyPond\n", encoding="utf-8")

            voices_dir = test_root / "+voices"
            configuration = json.loads(
                (REPOSITORY_ROOT / "+voices/input_jazz.json").read_text(encoding="utf-8")
            )
            configuration["Stuecke"]["folders"] = [
                "Patscheck_Ellington",
                "Patscheck_GlennMillerStory",
            ]
            (voices_dir / "input_jazz.json").write_text(
                json.dumps({"Stuecke": {"voices": [], "folders": []}}),
                encoding="utf-8",
            )
            (voices_dir / "input.json").write_text(
                json.dumps(configuration), encoding="utf-8"
            )

            self.run_command(
                [
                    sys.executable,
                    "+source/voicegen.py",
                    "--input-json",
                    "input.json",
                ],
                cwd=test_root,
            )

            generated_book = (voices_dir / "Eins.lytex").read_text(encoding="utf-8")
            generated_includes = sorted((test_root / "+includes").glob("*.ly"))
            include_lines = [
                f'    \\include "{include_file.resolve()}"'
                for include_file in generated_includes
            ]
            book_position = generated_book.index("\\book{")
            include_positions = [generated_book.index(line) for line in include_lines]

            self.assertEqual(include_positions, sorted(include_positions))
            self.assertTrue(all(position < book_position for position in include_positions))
            self.assertIn("rhythmark.ly", generated_book)
            self.assertIn(str(extra_include.resolve()), generated_book)
            self.assertNotIn("ignored.txt", generated_book)
            self.assertIn("Patscheck_Ellington_Eins_VEins.lytex", generated_book)
            self.assertIn(
                "Patscheck_GlennMillerStory_Eins_GlennMillerStory.lytex",
                generated_book,
            )

            generated_bookparts = list(
                source_folders["Patscheck_Ellington"].glob("Patscheck_Ellington_Eins_*.lytex")
            )
            self.assertTrue(generated_bookparts)
            self.assertTrue(
                any(
                    "\\ternaer" in bookpart.read_text(encoding="utf-8")
                    and "\\scoop" in bookpart.read_text(encoding="utf-8")
                    for bookpart in generated_bookparts
                )
            )
            glenn_bookpart = (
                source_folders["Patscheck_GlennMillerStory"]
                / "Patscheck_GlennMillerStory_Eins_GlennMillerStory.lytex"
            )
            self.assertIn("\\scoop", glenn_bookpart.read_text(encoding="utf-8"))

            self.run_command(
                ["lilypond-book", "--pdf", "Eins.lytex"],
                cwd=voices_dir,
            )
            self.run_command(
                ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "Eins.tex"],
                cwd=voices_dir,
            )

            legacy_includes = [
                test_root / "+includes" / filename
                for filename in (
                    "breaks.ly",
                    "dynamics.ly",
                    "expressive-markups.ly",
                    "tempo-markups.ly",
                )
            ]
            legacy_source = (
                '\\version "2.24.1"\n'
                + "".join(
                    f'\\include "{include.resolve()}"\n'
                    for include in legacy_includes
                )
                + r"""
\score {
  \new Staff \relative c' {
    c4\pCresc\mBreak
    d4^\pocoRit
    e4\solo
    f4\sec
    g4\pBreak
  }
}
"""
            )
            (voices_dir / "legacy_commands.ly").write_text(
                legacy_source,
                encoding="utf-8",
            )
            self.run_command(
                ["lilypond", "-o", "legacy_commands", "legacy_commands.ly"],
                cwd=voices_dir,
            )

if __name__ == "__main__":
    unittest.main()
