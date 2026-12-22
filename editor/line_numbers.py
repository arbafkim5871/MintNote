"""Canvas-based line number gutter synchronized with tk.Text (supports word wrap)."""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont


class LineNumbers(tk.Canvas):
    """Displays logical line numbers aligned with visual display lines (dlineinfo)."""

    def __init__(self, master: tk.Widget, text_widget: tk.Text, **kwargs) -> None:
        super().__init__(master, highlightthickness=0, bd=0, **kwargs)
        self.text_widget = text_widget
        self._font = tkfont.Font(font=text_widget.cget("font"))
        self._fg = "#3E583E"
        self._bg = "#B0CEB0"
        self.configure(bg=self._bg, width=44)

    def apply_style(self, bg: str, fg: str, font_tuple: tuple[str, int]) -> None:
        self._bg = bg
        self._fg = fg
        self._font = tkfont.Font(family=font_tuple[0], size=font_tuple[1])
        self.configure(bg=bg)
        self.redraw()

    def redraw(self, *_args) -> None:
        """Redraw line numbers matching visible display lines in text_widget."""
        self.delete("all")

        # Determine required width from total line count
        end_index = self.text_widget.index("end-1c")
        total_lines = int(end_index.split(".")[0]) if end_index else 1
        digits = max(3, len(str(total_lines)))
        char_w = self._font.measure("0")
        target_width = digits * char_w + 16
        if int(self.cget("width")) != target_width:
            self.configure(width=target_width)

        i = self.text_widget.index("@0,0")
        while True:
            dline = self.text_widget.dlineinfo(i)
            if dline is None:
                break
            y = dline[1]
            linenum = i.split(".")[0]
            self.create_text(
                target_width - 8,
                y,
                anchor="ne",
                text=linenum,
                fill=self._fg,
                font=self._font,
            )
            # Advance to next logical line (skips wrapped continuations)
            next_i = self.text_widget.index(f"{i}+1line linestart")
            if self.text_widget.compare(next_i, "==", i):
                break
            i = next_i
