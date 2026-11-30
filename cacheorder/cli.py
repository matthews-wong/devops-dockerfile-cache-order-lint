"""Command line entry point: lint each Dockerfile argument."""

import sys

from .parser import parse
from .rules import check

EXIT_CLEAN = 0
EXIT_FINDINGS = 1
EXIT_BAD_INPUT = 2


def main(paths: list[str]) -> int:
    if not paths:
        print("usage: python3 -m cacheorder Dockerfile [...]", file=sys.stderr)
        return EXIT_BAD_INPUT
    found = False
    for path in paths:
        try:
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
        except OSError as err:
            print(f"cannot read {path}: {err}", file=sys.stderr)
            return EXIT_BAD_INPUT
        for finding in check(parse(text)):
            found = True
            print(f"{path}:{finding.line}: {finding.rule} {finding.message}")
    return EXIT_FINDINGS if found else EXIT_CLEAN
