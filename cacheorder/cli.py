"""Command line entry point: lint each Dockerfile argument."""

import json
import sys

from .parser import parse
from .rules import check

EXIT_CLEAN = 0
EXIT_FINDINGS = 1
EXIT_BAD_INPUT = 2

FORMATS = ("text", "json")


def main(argv: list[str]) -> int:
    fmt = "text"
    paths: list[str] = []
    i = 0
    while i < len(argv):
        if argv[i] == "--format" and i + 1 < len(argv):
            fmt = argv[i + 1]
            i += 2
        else:
            paths.append(argv[i])
            i += 1

    if fmt not in FORMATS:
        print(f"unknown format {fmt!r}; choices: {', '.join(FORMATS)}", file=sys.stderr)
        return EXIT_BAD_INPUT
    if not paths:
        print("usage: python3 -m cacheorder [--format text|json] Dockerfile [...]",
              file=sys.stderr)
        return EXIT_BAD_INPUT

    all_findings: list[dict] = []
    bad_input = False

    for path in paths:
        try:
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
        except OSError as err:
            print(f"cannot read {path}: {err}", file=sys.stderr)
            bad_input = True
            continue
        for finding in check(parse(text)):
            all_findings.append({
                "file": path,
                "line": finding.line,
                "rule": finding.rule,
                "message": finding.message,
            })

    if bad_input:
        return EXIT_BAD_INPUT

    if fmt == "json":
        print(json.dumps(all_findings, indent=2))
    else:
        for f in all_findings:
            print(f"{f['file']}:{f['line']}: {f['rule']} {f['message']}")

    return EXIT_FINDINGS if all_findings else EXIT_CLEAN
