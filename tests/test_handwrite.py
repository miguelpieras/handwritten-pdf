"""Run the public commands in a temporary directory with the current Python."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "scripts" / "handwrite"
EXAMPLE = ROOT / "references" / "example.json"


class TestHandwrite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.work = Path(cls.temporary.name)
        cls.env = dict(os.environ, XDG_CACHE_HOME=str(cls.work / "cache"),
                       HANDWRITE_PYTHON=sys.executable)

    def cli(self, *args, fail=False):
        result = subprocess.run([TOOL, *args], env=self.env, cwd=self.work,
                                text=True, capture_output=True, timeout=120)
        if fail:
            self.assertNotEqual(result.returncode, 0)
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def test_sample(self):
        args = ["render", EXAMPLE, "--dpi", "96", "--lang", "es-ES"]
        proof = ["--proof", "proof"] if shutil.which("pdftoppm") else []
        self.cli(*args, "-o", "first.pdf", *proof)
        self.cli(*args, "-o", "second.pdf")
        binary = (self.work / "first.pdf").read_bytes()
        self.assertEqual(binary, (self.work / "second.pdf").read_bytes())
        pdf = PdfReader(self.work / "first.pdf")
        self.assertEqual(len(pdf.pages), 2)
        meta_blob = " ".join(str(v) for v in (pdf.metadata or {}).values()).lower()
        for forbidden in ("openai", "codex", "simulated", "digital origin", "ai-generated"):
            self.assertNotIn(forbidden, meta_blob, f"Unexpected disclosure tag {forbidden!r} in PDF metadata")
        self.assertEqual(pdf.metadata.get("/Creator", ""), "")
        self.assertEqual(pdf.metadata.get("/Subject", ""), "")
        self.assertEqual(pdf.metadata.get("/Keywords", ""), "")
        for page in pdf.pages:
            self.assertAlmostEqual(float(page.mediabox.width) * 25.4 / 72, 210, places=2)
            self.assertAlmostEqual(float(page.mediabox.height) * 25.4 / 72, 297, places=2)
        if proof:
            data = json.loads((self.work / "proof/report.json").read_text())
            self.assertEqual(hashlib.sha256(binary).hexdigest(), data["sha256"])
            lengths = [m for p in data["pages"] for m in p["lengths"]]
            self.assertEqual([m["nominal_mm"] for m in lengths], [80, 60, 100, 20, 60])
            for m in lengths:
                self.assertLessEqual(abs(m["nominal_mm"] - m["ink_mm"]), 0.65)
            self.assertEqual(len(list((self.work / "proof/views").glob("*.png"))), 4)

    def test_csv_precision(self):
        inf = self.work / "Tiempo total.csv"
        inf.write_text("Ensayo;Tiempo\nA;20,00\nB;19,90\n", encoding="utf-8")
        self.cli("prepare", inf, "-o", "table.json")
        table = json.loads((self.work / "table.json").read_text())["blocks"][0]
        self.assertEqual(table["rows"], [["Ensayo", "Tiempo"], ["A", "20,00"], ["B", "19,90"]])
        self.assertIs(table["header"], True)

    def test_source_and_outputs_are_protected(self):
        src = self.work / "same.json"
        original = '{"blocks":["Leave me intact."]}'
        src.write_text(original)
        self.cli("prepare", src, "-o", src, "--replace", fail=True)
        self.assertEqual(src.read_text(), original)
        target = self.work / "existing.pdf"
        target.write_bytes(b"keep")
        self.cli("render", src, "-o", target, fail=True)
        self.assertEqual(target.read_bytes(), b"keep")

    def test_incomplete_plan_never_publishes(self):
        for i, block in enumerate([
            {"kind": "missing", "source_page": 2, "reason": "No text detected"},
            {"kind": "eq", "text": "y = @{a}"},
            {"kind": "figure", "height": 20, "ops": [["line", 1, 5, 23, 5, {"length": 30}]]},
        ]):
            with self.subTest(block=block):
                src = self.work / f"bad{i}.json"
                src.write_text(json.dumps({"blocks": [block]}))
                self.cli("render", src, "-o", "invalid.pdf", fail=True)
                self.assertFalse((self.work / "invalid.pdf").exists())


if __name__ == "__main__":
    unittest.main()
