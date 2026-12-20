import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


class GenerateErrorHandlingTest(unittest.TestCase):
    def test_compiler_error_is_reported_and_stops_before_pdflatex(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            for relative in (
                "generate.sh",
                "+source/voicegen.py",
                "+source/lilyfunctions.py",
                "+source/lilypond_cleaner.py",
                "+voices/pieces.sqlite",
            ):
                destination = root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(REPOSITORY_ROOT / relative, destination)
            for relative in (
                "+templates",
                "+includes",
                "+lilypond/Patscheck_Ellington",
            ):
                shutil.copytree(REPOSITORY_ROOT / relative, root / relative)

            voices = root / "+voices"
            (voices / "input.json").write_text(
                json.dumps(
                    {
                        "Stuecke": {
                            "voices": ["Eins"],
                            "folders": ["Patscheck_Ellington"],
                        }
                    }
                ),
                encoding="utf-8",
            )

            fake_bin = root / "fake-bin"
            fake_bin.mkdir()
            python3 = fake_bin / "python3"
            python3.write_text(
                f"#!/bin/sh\nexec '{sys.executable}' \"$@\"\n",
                encoding="utf-8",
            )
            lilypond_book = fake_bin / "lilypond-book"
            lilypond_book.write_text(
                "#!/bin/sh\n"
                "printf '%s\\n' 'synthetic.ly:12: error: invalid note' >&2\n"
                "exit 1\n",
                encoding="utf-8",
            )
            python3.chmod(0o755)
            pdflatex_marker = root / "pdflatex-was-run"
            pdflatex = fake_bin / "pdflatex"
            pdflatex.write_text(
                f"#!/bin/sh\nprintf '%s\\n' ran > '{pdflatex_marker}'\n",
                encoding="utf-8",
            )
            lilypond_book.chmod(0o755)
            pdflatex.chmod(0o755)

            virtualenv = root / "venv" / "bin"
            virtualenv.mkdir(parents=True)
            (virtualenv / "activate").write_text(
                f'source "{Path(sys.executable).parent / "activate"}"\n'
                f'export PATH="{fake_bin}:$PATH"\n',
                encoding="utf-8",
            )

            result = subprocess.run(
                ["bash", "generate.sh"],
                cwd=root,
                env=os.environ.copy(),
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("synthetic.ly:12: error: invalid note", result.stderr)
            self.assertIn("Kompilierung mit lilypond-book fehlgeschlagen", result.stderr)
            self.assertFalse(pdflatex_marker.exists())


if __name__ == "__main__":
    unittest.main()
