"""Encoding detection, reading (cp949 fallback), and strict EUC-KR validation."""

from __future__ import annotations

import codecs
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple


@dataclass
class EncodingIssue:
    index: int
    line: int
    col: int
    char: str
    codepoint: str
    cp949_supported: bool


@dataclass
class ValidationResult:
    ok: bool
    target_encoding: str
    issues: List[EncodingIssue]
    message: str


def _index_to_line_col(text: str, index: int) -> Tuple[int, int]:
    """Convert 0-based character index to 1-based (line, col)."""
    prefix = text[:index]
    line = prefix.count("\n") + 1
    last_nl = prefix.rfind("\n")
    col = index - last_nl if last_nl != -1 else index + 1
    return line, col


def detect_and_read(path: Path) -> Tuple[str, str]:
    """
    Read file bytes and auto-detect encoding.
    Returns (decoded_text, detected_encoding).
    Order:
      1. UTF-8 with BOM (utf-8-sig)
      2. UTF-8 (no BOM)
      3. CP949 (covers EUC-KR + Windows ANSI extended Hangul)
      4. Fallback: UTF-8 with replacement
    """
    raw = path.read_bytes()

    if raw.startswith(codecs.BOM_UTF8):
        return raw.decode("utf-8-sig"), "utf-8-sig"

    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        pass

    try:
        return raw.decode("cp949"), "cp949"
    except UnicodeDecodeError:
        pass

    return raw.decode("utf-8", errors="replace"), "utf-8"


def read_with_encoding(path: Path, encoding: str) -> str:
    """Read file with a specific encoding (euc-kr uses cp949 fallback if needed)."""
    raw = path.read_bytes()
    if encoding == "utf-8-sig":
        return raw.decode("utf-8-sig", errors="replace")
    if encoding == "utf-8":
        return raw.decode("utf-8", errors="replace")
    if encoding == "euc-kr":
        try:
            return raw.decode("euc-kr")
        except UnicodeDecodeError:
            return raw.decode("cp949", errors="replace")
    if encoding == "cp949":
        return raw.decode("cp949", errors="replace")
    return raw.decode(encoding, errors="replace")


def _is_strict_euc_kr_char(ch: str) -> bool:
    """Return True if ch is valid in strict KS X 1001 EUC-KR (not CP949-only extension)."""
    if ord(ch) < 0x80:
        return True
    try:
        raw = ch.encode("cp949")
    except UnicodeEncodeError:
        return False
    if len(raw) == 2:
        b1, b2 = raw[0], raw[1]
        return 0xA1 <= b1 <= 0xFE and 0xA1 <= b2 <= 0xFE
    return False


def find_encoding_issues(text: str, target_encoding: str) -> List[EncodingIssue]:
    """Find all characters that cannot be encoded in target_encoding."""
    issues: List[EncodingIssue] = []
    for idx, ch in enumerate(text):
        if target_encoding == "euc-kr":
            ok = _is_strict_euc_kr_char(ch)
        else:
            try:
                ch.encode(target_encoding)
                ok = True
            except UnicodeEncodeError:
                ok = False
        if not ok:
            line, col = _index_to_line_col(text, idx)
            try:
                ch.encode("cp949")
                cp949_ok = True
            except UnicodeEncodeError:
                cp949_ok = False
            issues.append(
                EncodingIssue(
                    index=idx,
                    line=line,
                    col=col,
                    char=ch,
                    codepoint=f"U+{ord(ch):04X}",
                    cp949_supported=cp949_ok,
                )
            )
    return issues


def validate_for_save(
    text: str,
    target_encoding: str,
    strict_euc_kr_warning: bool = True,
) -> ValidationResult:
    """
    Validate text before saving with target_encoding.
    - For utf-8 / utf-8-sig: always ok (unless surrogate errors).
    - For euc-kr:
        If strict_euc_kr_warning is True, strictly check against 'euc-kr'.
        Even if strict is False, check against 'cp949' so characters are never silently lost.
    - For cp949: check against 'cp949'.
    """
    if target_encoding in ("utf-8", "utf-8-sig"):
        issues = find_encoding_issues(text, target_encoding)
        if not issues:
            return ValidationResult(True, target_encoding, [], "")
        return ValidationResult(
            False,
            target_encoding,
            issues,
            f"{target_encoding.upper()} 인코딩으로 변환할 수 없는 문자가 {len(issues)}개 있습니다.",
        )

    if target_encoding == "euc-kr":
        check_enc = "euc-kr" if strict_euc_kr_warning else "cp949"
        issues = find_encoding_issues(text, check_enc)
        if not issues:
            return ValidationResult(True, target_encoding, [], "")
        cp949_only = [i for i in issues if i.cp949_supported]
        if strict_euc_kr_warning and cp949_only:
            msg = (
                f"엄격한 EUC-KR 인코딩으로 변환할 수 없는 문자가 {len(issues)}개 발견되었습니다.\n"
                f"(이 중 {len(cp949_only)}개는 CP949(확장 완성형)에서만 지원됩니다.)"
            )
        else:
            msg = f"EUC-KR 인코딩으로 변환할 수 없는 문자가 {len(issues)}개 발견되었습니다."
        return ValidationResult(False, target_encoding, issues, msg)

    # cp949 or any other encoding
    issues = find_encoding_issues(text, target_encoding)
    if not issues:
        return ValidationResult(True, target_encoding, [], "")
    return ValidationResult(
        False,
        target_encoding,
        issues,
        f"{target_encoding.upper()} 인코딩으로 변환할 수 없는 문자가 {len(issues)}개 발견되었습니다.",
    )


def save_text_file(path: Path, text: str, encoding: str) -> None:
    """Write text to path using exact encoding."""
    data = text.encode(encoding)
    path.write_bytes(data)
