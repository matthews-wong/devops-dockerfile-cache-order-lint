import json
import tempfile
import unittest
from pathlib import Path

from cacheorder.cli import EXIT_BAD_INPUT, EXIT_CLEAN, EXIT_FINDINGS, main
from cacheorder.parser import parse
from cacheorder.rules import CACHE001, CACHE002, CACHE003, check

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def rules_for(name: str) -> list[str]:
    text = (FIXTURES / name).read_text(encoding="utf-8")
    return [f.rule for f in check(parse(text))]


class CacheOrderTest(unittest.TestCase):
    def test_manifest_first_multistage_is_clean(self):
        self.assertEqual(rules_for("good.Dockerfile"), [])

    def test_broad_copy_before_install(self):
        self.assertEqual(rules_for("broad-copy.Dockerfile"), [CACHE001])

    def test_install_without_manifest(self):
        self.assertEqual(rules_for("no-manifest.Dockerfile"), [CACHE002])

    def test_continuation_lines_are_joined(self):
        self.assertEqual(rules_for("continuation.Dockerfile"), [CACHE001])

    def test_stages_are_independent(self):
        text = "FROM a\nCOPY . .\nFROM b\nCOPY package.json ./\nRUN npm ci\n"
        self.assertEqual(check(parse(text)), [])

    def test_finding_reports_install_line(self):
        findings = check(parse("FROM a\nCOPY . .\nRUN npm ci\n"))
        self.assertEqual(findings[0].line, 3)

    def test_apt_install_after_broad_copy_flagged(self):
        # apt-get (line 4) fires CACHE003 before pip (line 5) fires CACHE001
        self.assertEqual(rules_for("apt-after-copy.Dockerfile"), [CACHE003, CACHE001])

    def test_apt_install_before_broad_copy_is_clean(self):
        text = (
            "FROM ubuntu:22.04\n"
            "RUN apt-get update && apt-get install -y libssl-dev\n"
            "COPY requirements.txt .\n"
            "RUN pip3 install -r requirements.txt\n"
            "COPY . /app\n"
        )
        self.assertEqual(check(parse(text)), [])


class CLIFormatTest(unittest.TestCase):
    def _write_fixture(self, content: str) -> str:
        f = tempfile.NamedTemporaryFile(mode="w", suffix=".Dockerfile", delete=False)
        f.write(content)
        f.close()
        return f.name

    def test_text_format_default(self):
        path = self._write_fixture("FROM a\nCOPY . .\nRUN npm ci\n")
        rc = main([path])
        self.assertEqual(rc, EXIT_FINDINGS)

    def test_json_format_returns_list(self):
        import io
        from contextlib import redirect_stdout
        path = self._write_fixture("FROM a\nCOPY . .\nRUN npm ci\n")
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["--format", "json", path])
        self.assertEqual(rc, EXIT_FINDINGS)
        result = json.loads(buf.getvalue())
        self.assertIsInstance(result, list)
        self.assertEqual(result[0]["rule"], CACHE001)
        self.assertIn("file", result[0])
        self.assertIn("line", result[0])
        self.assertIn("message", result[0])

    def test_json_format_clean_returns_empty_list(self):
        import io
        from contextlib import redirect_stdout
        path = self._write_fixture(
            "FROM a\nCOPY package.json .\nRUN npm ci\nCOPY . .\n"
        )
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["--format", "json", path])
        self.assertEqual(rc, EXIT_CLEAN)
        self.assertEqual(json.loads(buf.getvalue()), [])

    def test_unknown_format_returns_bad_input(self):
        path = self._write_fixture("FROM a\n")
        rc = main(["--format", "xml", path])
        self.assertEqual(rc, EXIT_BAD_INPUT)

    def test_no_paths_returns_bad_input(self):
        self.assertEqual(main([]), EXIT_BAD_INPUT)


if __name__ == "__main__":
    unittest.main()
