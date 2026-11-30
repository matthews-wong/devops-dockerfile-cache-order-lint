import unittest
from pathlib import Path

from cacheorder.parser import parse
from cacheorder.rules import CACHE001, CACHE002, check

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


if __name__ == "__main__":
    unittest.main()
