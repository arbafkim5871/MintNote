"""Configuration, themes, font fallback logic, and persistent settings."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from tkinter import font as tkfont
from typing import Dict, List, Optional

APP_TITLE = "Memo - Python Text Editor"
SETTINGS_PATH = Path.home() / ".memo_editor_settings.json"

# Novelpia-style character count exclusion characters (easy to modify here)
# Default excludes: whitespace (\s) and punctuation (. " ' ! ?)
NOVELPIA_EXCLUDE_CHARS = r"""\s."\'!?"""
NOVELPIA_EXCLUDE_PATTERN = rf"[{NOVELPIA_EXCLUDE_CHARS}]"

# Supported encoding identifiers
ENCODINGS = [
    "utf-8",
    "utf-8-sig",
    "euc-kr",
    "cp949",
]

ENCODING_LABELS: Dict[str, str] = {
    "utf-8": "UTF-8",
    "utf-8-sig": "UTF-8 (BOM)",
    "euc-kr": "EUC-KR (ANSI)",
    "cp949": "CP949 (확장 완성형)",
}

# Preferred fonts in priority order
PREFERRED_FONTS: List[str] = [
    "D2Coding",
    "맑은 고딕",
    "Malgun Gothic",
    "Consolas",
    "Courier New",
]

# Themes
THEMES: Dict[str, Dict[str, str]] = {
    "eye_comfort": {
        "name": "눈에 편한 바탕",
        "bg": "#C0DCC0",           # RGB(192, 220, 192)
        "fg": "#1B2A1B",           # Dark green-charcoal for comfortable contrast
        "insert_bg": "#1B2A1B",
        "select_bg": "#7DA87D",
        "select_fg": "#0D1A0D",
        "line_bg": "#B0CEB0",
        "line_fg": "#3E583E",
        "current_line_bg": "#B4D4B4",
        "status_bg": "#A9C8A9",
        "status_fg": "#1B2A1B",
        "accent_fg": "#0F4C24",
    },
    "light": {
        "name": "라이트",
        "bg": "#FFFFFF",
        "fg": "#1F2328",
        "insert_bg": "#1F2328",
        "select_bg": "#ADD6FF",
        "select_fg": "#000000",
        "line_bg": "#F3F4F6",
        "line_fg": "#6B7280",
        "current_line_bg": "#F0F6FF",
        "status_bg": "#E5E7EB",
        "status_fg": "#1F2328",
        "accent_fg": "#0B57D0",
    },
    "dark": {
        "name": "다크",
        "bg": "#1E1E1E",
        "fg": "#D4D4D4",
        "insert_bg": "#FFFFFF",
        "select_bg": "#264F78",
        "select_fg": "#FFFFFF",
        "line_bg": "#252526",
        "line_fg": "#858585",
        "current_line_bg": "#2A2D2E",
        "status_bg": "#2D2D30",
        "status_fg": "#D4D4D4",
        "accent_fg": "#7FD69B",
    },
}

DEFAULT_THEME = "eye_comfort"


@dataclass
class EditorSettings:
    theme: str = DEFAULT_THEME
    font_family: str = "D2Coding"
    font_size: int = 12
    word_wrap: bool = True
    strict_euc_kr_warning: bool = True
    novelpia_exclude_chars: str = NOVELPIA_EXCLUDE_CHARS
    default_encoding: str = "utf-8"

    def save(self, path: Path = SETTINGS_PATH) -> None:
        try:
            path.write_text(
                json.dumps(asdict(self), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError:
            pass

    @classmethod
    def load(cls, path: Path = SETTINGS_PATH) -> "EditorSettings":
        if not path.exists():
            return cls()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            valid_keys = {f for f in cls.__dataclass_fields__}
            filtered = {k: v for k, v in data.items() if k in valid_keys}
            settings = cls(**filtered)
            if settings.theme not in THEMES:
                settings.theme = DEFAULT_THEME
            if settings.default_encoding not in ENCODINGS:
                settings.default_encoding = "utf-8"
            return settings
        except (OSError, json.JSONDecodeError, TypeError):
            return cls()


def resolve_font_family(
    preferred: str,
    available_families: Optional[List[str]] = None,
) -> str:
    """Return the first available font family, falling back cleanly."""
    if available_families is None:
        try:
            available_families = list(tkfont.families())
        except Exception:
            available_families = []

    available_lower = {f.lower(): f for f in available_families}

    candidates = [preferred] + [f for f in PREFERRED_FONTS if f != preferred]
    for name in candidates:
        match = available_lower.get(name.lower())
        if match:
            return match

    return "TkFixedFont"
