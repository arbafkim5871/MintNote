"""Text cleanup utilities and live character counters."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .config import NOVELPIA_EXCLUDE_CHARS


@dataclass
class CharCounts:
    total_with_spaces: int
    without_spaces: int
    novelpia: int


def count_characters(text: str, novelpia_exclude_chars: str = NOVELPIA_EXCLUDE_CHARS) -> CharCounts:
    """Compute total, no-space, and Novelpia-style character counts."""
    total = len(text)
    without_spaces = len(re.sub(r"\s", "", text))
    pattern = rf"[{novelpia_exclude_chars}]"
    novelpia = len(re.sub(pattern, "", text))
    return CharCounts(
        total_with_spaces=total,
        without_spaces=without_spaces,
        novelpia=novelpia,
    )


def strip_lines(text: str) -> str:
    """Strip leading and trailing whitespace from every line."""
    lines = text.splitlines(keepends=True)
    result = []
    for line in lines:
        if line.endswith("\r\n"):
            result.append(line[:-2].strip() + "\r\n")
        elif line.endswith("\n"):
            result.append(line[:-1].strip() + "\n")
        elif line.endswith("\r"):
            result.append(line[:-1].strip() + "\r")
        else:
            result.append(line.strip())
    return "".join(result)


def collapse_blank_lines(text: str) -> str:
    """Collapse 2 or more consecutive blank lines into a single blank line."""
    return re.sub(r"\r?\n(?:[ \t]*\r?\n){2,}", "\n\n", text)


def remove_all_blank_lines(text: str) -> str:
    """Remove all blank (empty or whitespace-only) lines."""
    lines = text.splitlines(keepends=True)
    return "".join(line for line in lines if line.strip() != "")
