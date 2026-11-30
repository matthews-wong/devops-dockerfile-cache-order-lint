"""Layer-cache ordering rules, evaluated per build stage."""

import re
from dataclasses import dataclass

from .parser import Instruction

CACHE001 = "CACHE001"
CACHE002 = "CACHE002"

# Only installs that read a manifest; `pip install .` legitimately needs the source.
INSTALL = re.compile(
    r"\b(npm (ci|install)|yarn install|pnpm install|pip3? install .*-r\b"
    r"|poetry install|bundle install|composer install|go mod download)\b"
)
MANIFEST = re.compile(
    r"(package[\w*-]*\.json|yarn\.lock|pnpm-lock\.yaml|requirements[\w.-]*\.txt"
    r"|pyproject\.toml|poetry\.lock|Gemfile(\.lock)?|composer\.(json|lock)|go\.(mod|sum))"
)
COPY_KEYWORDS = {"COPY", "ADD"}


@dataclass(frozen=True)
class Finding:
    rule: str
    line: int
    message: str


def _sources(args: str) -> list[str]:
    parts = [p for p in args.split() if not p.startswith("--")]
    return parts[:-1]


def _is_broad_copy(ins: Instruction) -> bool:
    if ins.keyword not in COPY_KEYWORDS or "--from=" in ins.args:
        return False
    return any(src in (".", "./") for src in _sources(ins.args))


def _stages(instructions: list[Instruction]) -> list[list[Instruction]]:
    stages: list[list[Instruction]] = []
    for ins in instructions:
        if ins.keyword == "FROM" or not stages:
            stages.append([])
        stages[-1].append(ins)
    return stages


def check(instructions: list[Instruction]) -> list[Finding]:
    findings: list[Finding] = []
    for stage in _stages(instructions):
        broad_line = 0
        manifest_seen = False
        for ins in stage:
            if ins.keyword in COPY_KEYWORDS and MANIFEST.search(ins.args):
                manifest_seen = True
            if _is_broad_copy(ins) and not broad_line:
                broad_line = ins.line
            if ins.keyword != "RUN" or not INSTALL.search(ins.args):
                continue
            if broad_line:
                findings.append(Finding(
                    CACHE001, ins.line,
                    f"dependency install follows the broad copy on line {broad_line}; "
                    "copy only the manifest first",
                ))
            elif not manifest_seen:
                findings.append(Finding(
                    CACHE002, ins.line,
                    "dependency install has no manifest copied before it",
                ))
    return findings
