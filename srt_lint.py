"""Validate SubRip subtitle files without additional Python packages."""

import argparse
import re
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path


CUE_NUMBER = re.compile(r"[0-9]+")
TIMESTAMP = r"([0-9]{2}:[0-5][0-9]:[0-5][0-9],[0-9]{3})"
POSITION = r"[ \t]+X1:[0-9]+[ \t]+X2:[0-9]+[ \t]+Y1:[0-9]+[ \t]+Y2:[0-9]+"
TIMING = re.compile(rf"{TIMESTAMP}[ \t]+-->[ \t]+{TIMESTAMP}(?:{POSITION})?")


@dataclass(frozen=True)
class Diagnostic:
    line: int
    message: str


@dataclass(frozen=True)
class CueTiming:
    number: int
    line: int
    start_ms: int
    end_ms: int


def cue_blocks(text: str) -> Iterator[tuple[int, list[str]]]:
    """Yield each nonempty block and its one-based opening line number."""
    lines: list[str] = []
    first_line = 1
    for line_number, line in enumerate(text.split("\n"), start=1):
        if line.strip():
            if not lines:
                first_line = line_number
            lines.append(line)
        elif lines:
            yield first_line, lines
            lines = []
    if lines:
        yield first_line, lines


def milliseconds(timestamp: str) -> int:
    clock, fraction = timestamp.split(",")
    hours, minutes, seconds = map(int, clock.split(":"))
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + int(fraction)


def overlap_diagnostics(timings: list[CueTiming]) -> Iterator[Diagnostic]:
    furthest_end = None
    for cue in sorted(timings, key=lambda timing: timing.start_ms):
        if furthest_end is None:
            furthest_end = cue
            continue
        if cue.start_ms < furthest_end.end_ms:
            yield Diagnostic(cue.line, f"cue {cue.number} overlaps cue {furthest_end.number}")
        if cue.end_ms > furthest_end.end_ms:
            furthest_end = cue


def lint_srt(text: str, *, check_overlaps: bool = False) -> list[Diagnostic]:
    """Return findings for decoded SRT text with universal newlines applied."""
    diagnostics: list[Diagnostic] = []
    timings: list[CueTiming] = []
    has_cues = False

    for expected_number, (first_line, lines) in enumerate(cue_blocks(text), start=1):
        has_cues = True
        cue_number = lines[0].strip()
        if not CUE_NUMBER.fullmatch(cue_number) or cue_number.lstrip("0") != str(expected_number):
            diagnostics.append(Diagnostic(first_line, f"expected cue number {expected_number}"))

        if len(lines) < 2:
            diagnostics.append(Diagnostic(first_line, f"cue {expected_number} is missing its timing line"))
            continue

        timing_line = first_line + 1
        timing = TIMING.fullmatch(lines[1].strip())
        if timing is None:
            diagnostics.append(Diagnostic(
                timing_line,
                f"cue {expected_number} needs timestamps in HH:MM:SS,mmm --> HH:MM:SS,mmm format",
            ))
        else:
            start_ms, end_ms = map(milliseconds, timing.groups())
            if start_ms >= end_ms:
                diagnostics.append(Diagnostic(timing_line, f"cue {expected_number} must end after it starts"))
            else:
                timings.append(CueTiming(expected_number, timing_line, start_ms, end_ms))

        if len(lines) == 2:
            diagnostics.append(Diagnostic(timing_line, f"cue {expected_number} has no subtitle text"))

    if not has_cues:
        diagnostics.append(Diagnostic(1, "file contains no subtitle cues"))
    if check_overlaps:
        diagnostics.extend(overlap_diagnostics(timings))
    return sorted(diagnostics, key=lambda diagnostic: diagnostic.line)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", metavar="FILE", type=Path, nargs="+", help="UTF-8 SRT files to validate")
    parser.add_argument("--check-overlaps", action="store_true", help="report overlapping cue time ranges")
    args = parser.parse_args(argv)

    status = 0
    for path in args.files:
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError) as error:
            print(f"{path}: could not read UTF-8 input: {error}", file=sys.stderr)
            status = 2
            continue

        diagnostics = lint_srt(text, check_overlaps=args.check_overlaps)
        for diagnostic in diagnostics:
            print(f"{path}:{diagnostic.line}: {diagnostic.message}", file=sys.stderr)
        if diagnostics and status == 0:
            status = 1

    return status


if __name__ == "__main__":
    raise SystemExit(main())
