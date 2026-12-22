"""Automated verification tests for the Memo desktop text editor."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from editor.config import (
    DEFAULT_THEME,
    THEMES,
    EditorSettings,
    resolve_font_family,
)
from editor.encoding_utils import (
    detect_and_read,
    save_text_file,
    validate_for_save,
)
from editor.text_utils import (
    collapse_blank_lines,
    count_characters,
    remove_all_blank_lines,
    strip_lines,
)


class TestMemoEditorCore(unittest.TestCase):
    def test_default_eye_comfort_theme(self) -> None:
        self.assertEqual(DEFAULT_THEME, "eye_comfort")
        self.assertEqual(THEMES["eye_comfort"]["bg"].upper(), "#C0DCC0")

    def test_font_fallback(self) -> None:
        # When D2Coding is available, pick D2Coding
        self.assertEqual(
            resolve_font_family("D2Coding", ["Arial", "맑은 고딕", "D2Coding"]),
            "D2Coding",
        )
        # When D2Coding is missing, fall back to 맑은 고딕
        self.assertEqual(
            resolve_font_family("D2Coding", ["Arial", "맑은 고딕"]),
            "맑은 고딕",
        )

    def test_cp949_detection_and_strict_euc_kr_warning(self) -> None:
        # '똠', '뷁', '쀍' are valid in cp949 but fail strict euc-kr
        sample_text = "일반 한글과 확장 한글: 똠방각하, 뷁, 쀍\n다음 줄"
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "cp949_test.txt"
            p.write_bytes(sample_text.encode("cp949"))

            read_text, detected = detect_and_read(p)
            self.assertEqual(detected, "cp949")
            self.assertEqual(read_text, sample_text)

            # Strict euc-kr validation should flag the cp949-only chars
            strict_res = validate_for_save(
                read_text, "euc-kr", strict_euc_kr_warning=True
            )
            self.assertFalse(strict_res.ok)
            self.assertTrue(len(strict_res.issues) >= 3)
            self.assertTrue(all(i.cp949_supported for i in strict_res.issues))

            # Non-strict euc-kr (cp949 check) passes for cp949-compatible chars
            nonstrict_res = validate_for_save(
                read_text, "euc-kr", strict_euc_kr_warning=False
            )
            self.assertTrue(nonstrict_res.ok)

            # Saving as cp949 and utf-8 both succeed
            out_cp949 = Path(tmp) / "out_cp949.txt"
            save_text_file(out_cp949, read_text, "cp949")
            self.assertEqual(out_cp949.read_bytes().decode("cp949"), sample_text)

            out_utf8 = Path(tmp) / "out_utf8.txt"
            save_text_file(out_utf8, read_text, "utf-8")
            self.assertEqual(out_utf8.read_bytes().decode("utf-8"), sample_text)

    def test_text_cleanup_tools(self) -> None:
        raw = "  hello  \n\n\n\n   world   \n\nend"
        self.assertEqual(strip_lines(raw), "hello\n\n\n\nworld\n\nend")
        self.assertEqual(collapse_blank_lines(raw), "  hello  \n\n   world   \n\nend")
        self.assertEqual(remove_all_blank_lines(raw), "  hello  \n   world   \nend")

    def test_novelpia_char_counter(self) -> None:
        text = '안녕! "세계"?\n\t테스트...'
        counts = count_characters(text)
        self.assertEqual(counts.total_with_spaces, len(text))
        # Excluding whitespace and . " ' ! ? leaves: 안녕세계테스트 (7 chars)
        self.assertEqual(counts.novelpia, 7)

    def test_gui_word_wrap_line_numbers_and_undo(self) -> None:
        """Smoke test GUI widgets (withdrawn window)."""
        from editor.app import MemoApp

        app = MemoApp(settings=EditorSettings())
        app.withdraw()
        try:
            tab = app.current_tab()
            self.assertIsNotNone(tab)
            assert tab is not None

            # Verify default theme background RGB(192, 220, 192)
            self.assertEqual(tab.text.cget("bg").upper(), "#C0DCC0")

            # Verify word wrap toggle updates wrap and scrollbar visibility
            tab.set_word_wrap(True)
            self.assertEqual(tab.text.cget("wrap"), "word")
            tab.set_word_wrap(False)
            self.assertEqual(tab.text.cget("wrap"), "none")
            tab.set_word_wrap(True)
            app.update_idletasks()
            tab.line_numbers.redraw()

            # Verify cleanup + Undo restores exact text
            original = "  첫 줄  \n\n\n\n  둘째 줄  "
            tab.set_text(original, mark_clean=True)
            app.cleanup_remove_blank_lines()
            self.assertEqual(tab.get_text(), "  첫 줄  \n  둘째 줄  ")
            app.edit_undo()
            self.assertEqual(tab.get_text(), original)
        finally:
            app.destroy()


if __name__ == "__main__":
    unittest.main(verbosity=2)
