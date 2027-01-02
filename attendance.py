"""Exact-count attendance projection for a supplied sequence; no school data or policy."""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from fractions import Fraction
from typing import Iterator


def _count(value: int, name: str) -> int:
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} must be a non-negative whole number")
    return value


def _pattern(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("pattern must contain A (attend) and M (miss)")
    normalized = "".join(value.upper().split())
    if not normalized or any(mark not in "AM" for mark in normalized):
        raise ValueError("pattern must contain A (attend) and M (miss)")
    return normalized


def percentage_target(value: str) -> Fraction:
    """Parse a decimal percent exactly, e.g. '75.5' means 151/200."""
    if not isinstance(value, str) or not re.fullmatch(r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)", value.strip()):
        raise ValueError("target must be a decimal percentage from 0 to 100")
    target = Fraction(value.strip()) / 100
    if not 0 <= target <= 1:
        raise ValueError("target must be a decimal percentage from 0 to 100")
    return target


@dataclass(frozen=True)
class Attendance:
    attended: int
    total: int

    def __post_init__(self) -> None:
        _count(self.attended, "attended")
        _count(self.total, "total")
        if self.attended > self.total:
            raise ValueError("attended cannot exceed total classes")

    @property
    def fraction(self) -> Fraction | None:
        return Fraction(self.attended, self.total) if self.total else None

    def project(self, pattern: str, cycles: int) -> Attendance:
        """Exact final counts for repeated future pattern, without allocating every step."""
        marks = _pattern(pattern)
        cycles = _count(cycles, "cycles")
        return Attendance(self.attended + marks.count("A") * cycles,
                          self.total + len(marks) * cycles)

    def trajectory(self, pattern: str, cycles: int) -> Iterator[Attendance]:
        """Yield initial counts and each subsequent class; preserve binary phase."""
        marks = _pattern(pattern)
        cycles = _count(cycles, "cycles")
        state = self
        yield state
        for _ in range(cycles):
            for mark in marks:
                state = Attendance(state.attended + (1 if mark == "A" else 0),
                                   state.total + 1)
                yield state

    def minimum_attends(self, target: Fraction) -> int | None:
        """Minimum consecutive attended classes to meet target, or None if impossible."""
        if not isinstance(target, Fraction) or not 0 <= target <= 1:
            raise ValueError("target fraction must be between 0 and 1")
        if self.total == 0:
            return 1  # no attendance percentage can yet be defined
        if self.fraction >= target:
            return 0
        if target == 1:
            return None  # historical misses prevent ever reaching exact 100%
        needed = (target * self.total - self.attended) / (1 - target)
        return -(-needed.numerator // needed.denominator)

    def receipt(self) -> dict:
        fraction = self.fraction
        return {
            "attended": self.attended,
            "total": self.total,
            "fraction": str(fraction) if fraction is not None else None,
            "percent_approx": f"{float(fraction * 100):.2f}" if fraction is not None else None,
        }


def _write_cli_output(text: str, *, machine: bool = False) -> None:
    stream = sys.stdout
    buffer = getattr(stream, "buffer", None)
    # File and pipe receipts must be portable, independent of the locale or
    # PYTHONIOENCODING. JSON is always UTF-8, even on a legacy terminal.
    if buffer is not None and (machine or not stream.isatty()):
        buffer.write((text + "\n").encode("utf-8"))
        buffer.flush()
        return
    # A human using a legacy terminal should still see the calculations;
    # display unsupported glyphs as explicit escapes rather than losing them.
    if not machine and stream.isatty():
        encoding = getattr(stream, "encoding", None) or "utf-8"
        text = text.encode(encoding, errors="backslashreplace").decode(encoding)
    print(text, file=stream)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in [
        ("project", "project attendance after a repeated class pattern"),
        ("target", "minimum consecutive attended classes for a supplied target"),
    ]:
        command = commands.add_parser(name, help=help_text)
        command.add_argument("--attended", type=int, required=True)
        command.add_argument("--total", type=int, required=True)
        command.add_argument("--json", action="store_true", help="machine-readable exact count receipt")
        if name == "project":
            command.add_argument("--pattern", required=True, help="A=attend, M=miss, e.g. AAM")
            command.add_argument("--cycles", type=int, required=True)
        else:
            command.add_argument("--percent", required=True, help="decimal percentage, e.g. 75")
    args = parser.parse_args(argv)
    try:
        initial = Attendance(args.attended, args.total)
        if args.command == "project":
            marks = _pattern(args.pattern)
            final = initial.project(marks, args.cycles)
            result = {
                "kind": "projection", "initial": initial.receipt(), "pattern": marks,
                "cycles": args.cycles, "final": final.receipt(),
            }
        else:
            target = percentage_target(args.percent)
            needed = initial.minimum_attends(target)
            result = {
                "kind": "target", "initial": initial.receipt(), "target_fraction": str(target),
                "minimum_consecutive_attends": needed,
                "status": ("unreachable" if needed is None else "already_met" if needed == 0
                           else "reachable"),
                "final": initial.project("A", needed).receipt() if needed is not None else None,
            }
    except ValueError as error:
        parser.error(str(error))

    if args.json:
        _write_cli_output(json.dumps(result, ensure_ascii=False), machine=True)
    else:
        lines = []
        if result["kind"] == "target":
            needed = result["minimum_consecutive_attends"]
            if needed is None:
                lines.append("Exact target cannot be reached by attending more classes.")
            else:
                lines.append(f"Minimum consecutive attended classes: {needed}")
        if result["final"] is not None:
            final = result["final"]
            percent = final["percent_approx"]
            description = f"{percent}% (rounded)" if percent is not None else "percentage undefined"
            lines.append(f"Attendance: {final['attended']}/{final['total']} — {description}")
        _write_cli_output("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
