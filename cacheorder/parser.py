"""Split a Dockerfile into instructions, joining backslash continuations."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Instruction:
    line: int
    keyword: str
    args: str


def _join(start: int, parts: list[str]) -> Instruction:
    keyword, _, args = " ".join(p for p in parts if p).partition(" ")
    return Instruction(start, keyword.upper(), args.strip())


def parse(text: str) -> list[Instruction]:
    instructions: list[Instruction] = []
    pending: list[str] = []
    start = 0
    for number, raw in enumerate(text.splitlines(), start=1):
        stripped = raw.strip()
        if not pending and (not stripped or stripped.startswith("#")):
            continue
        if not pending:
            start = number
        if stripped.endswith("\\"):
            pending.append(stripped[:-1].strip())
            continue
        pending.append(stripped)
        instructions.append(_join(start, pending))
        pending = []
    # A trailing continuation with nothing after it is still an instruction.
    if pending:
        instructions.append(_join(start, pending))
    return instructions
