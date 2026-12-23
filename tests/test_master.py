"""Verify the downloadable directory without access to sibling repositories."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tools.build_site import archive

ROOT = Path(__file__).resolve().parents[1]
ID = "mechanical-engineering-drawing"


class MasterTest(unittest.TestCase):
    def test_packaged_tools(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            z = folder / "master.zip"
            archive(z, [ID])
            with ZipFile(z) as skill:
                names = skill.namelist()
                self.assertTrue(all(n.startswith(ID + "/") for n in names))
                self.assertFalse(
                    any("mcp" in n.lower() or "__pycache__" in n for n in names)
                )
                self.assertEqual(sum(n.endswith("/SKILL.md") for n in names), 1)
                self.assertEqual(sum("/references/topics/" in n for n in names), 13)
                skill.extractall(folder)
            m = folder / ID

            def run(*args, expected=0):
                result = subprocess.run(
                    [sys.executable, "-I", "-B", "-S", m / "scripts/draw.py", *args],
                    capture_output=True,
                    cwd=folder,
                )
                self.assertEqual(
                    result.returncode,
                    expected,
                    result.stderr.decode("utf8", errors="replace"),
                )
                return json.loads(result.stdout.decode("utf8"))

            self.assertEqual(
                run("search", "GB/T 1182", "--json")[0]["id"], "GB/T 1182-2018"
            )
            self.assertFalse(run("calc", m / "assets/tolerance/stack.json")["release"])
            self.assertFalse(
                run("process", m / "scripts/gbmech/sample/plan.json", "--out", "cards")[
                    "issues"
                ]
            )
            report = "cards/process-review.json"
            run("prepare", report, "--out", "blank")
            findings = run(
                "check",
                report,
                "blank/first-article.csv",
                "--out",
                "checks",
                expected=1,
            )
            self.assertEqual(findings["counts"]["pending"], 30)
            run("blind", m / "scripts/gbmech/sample/after.pdf", "--out", "reader")
            self.assertEqual(
                {p.name for p in (folder / "reader").iterdir()},
                {"readback.md", "prompt.txt", "sheet.pdf", "source.json"},
            )
            (folder / "copy").mkdir()
            (folder / "copy/review-manifest.json").write_text(
                '{"sha256":{"review.html":"bad"}}', encoding="utf8"
            )
            self.assertEqual(
                run("verify", "copy", expected=1)["changed"], ["review.html"]
            )

    def test_synced(self):
        subprocess.run(
            [sys.executable, "-B", ROOT / "tools/sync_master.py", "--check"], check=True
        )
