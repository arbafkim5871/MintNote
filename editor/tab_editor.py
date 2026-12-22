"""Per-tab editor component holding independent document state."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import ttk
from typing import Callable, Optional

from .line_numbers import LineNumbers


class TabEditor(ttk.Frame):
    """A single editor tab with its own text buffer, line numbers, path, encoding, and dirty flag."""

    def __init__(
        self,
        master: tk.Widget,
        encoding: str = "utf-8",
        word_wrap: bool = True,
        on_change: Optional[Callable[[], None]] = None,
    ) -> None:
        super().__init__(master)
        self.file_path: Optional[Path] = None
        self.encoding: str = encoding
        self.modified: bool = False
        self._on_change = on_change
        self._suppress_modified = False

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self.text = tk.Text(
            self,
            undo=True,
            maxundo=-1,
            autoseparators=True,
            wrap="word" if word_wrap else "none",
            borderwidth=0,
            highlightthickness=0,
            padx=6,
            pady=4,
        )
        self.line_numbers = LineNumbers(self, self.text)

        self.v_scroll = ttk.Scrollbar(self, orient="vertical", command=self._on_yview)
        self.h_scroll = ttk.Scrollbar(self, orient="horizontal", command=self.text.xview)
        self.text.configure(
            yscrollcommand=self._on_text_yscroll,
            xscrollcommand=self.h_scroll.set,
        )

        self.line_numbers.grid(row=0, column=0, sticky="ns")
        self.text.grid(row=0, column=1, sticky="nsew")
        self.v_scroll.grid(row=0, column=2, sticky="ns")
        self.h_scroll.grid(row=1, column=1, sticky="ew")

        if word_wrap:
            self.h_scroll.grid_remove()

        self.text.bind("<<Modified>>", self._on_modified)
        self.text.bind("<KeyRelease>", self._schedule_redraw)
        self.text.bind("<ButtonRelease>", self._schedule_redraw)
        self.text.bind("<Configure>", self._schedule_redraw)
        self.text.bind("<MouseWheel>", self._schedule_redraw)

    def _on_yview(self, *args) -> None:
        self.text.yview(*args)
        self.line_numbers.redraw()

    def _on_text_yscroll(self, first: str, last: str) -> None:
        self.v_scroll.set(first, last)
        self.line_numbers.redraw()

    def _schedule_redraw(self, *_args) -> None:
        self.after_idle(self.line_numbers.redraw)

    def _on_modified(self, *_args) -> None:
        if self.text.edit_modified():
            if not self._suppress_modified:
                self.modified = True
            self.text.edit_modified(False)
            self._schedule_redraw()
            if self._on_change:
                self._on_change()

    def get_text(self) -> str:
        """Return full buffer text without Tk's trailing newline."""
        return self.text.get("1.0", "end-1c")

    def set_text(self, content: str, mark_clean: bool = True) -> None:
        self._suppress_modified = True
        self.text.delete("1.0", "end")
        self.text.insert("1.0", content)
        self.text.edit_reset()
        self.text.edit_modified(False)
        if mark_clean:
            self.modified = False
        self._suppress_modified = False
        self.line_numbers.redraw()
        if self._on_change:
            self._on_change()

    def replace_all_with_undo(self, new_content: str) -> None:
        """Replace entire text inside a single atomic undo group."""
        current = self.get_text()
        if current == new_content:
            return
        self.text.configure(autoseparators=False)
        try:
            self.text.edit_separator()
            self.text.delete("1.0", "end-1c")
            self.text.insert("1.0", new_content)
            self.text.edit_separator()
        finally:
            self.text.configure(autoseparators=True)
        self.line_numbers.redraw()
        if self._on_change:
            self._on_change()

    def set_word_wrap(self, enabled: bool) -> None:
        self.text.configure(wrap="word" if enabled else "none")
        if enabled:
            self.h_scroll.grid_remove()
        else:
            self.h_scroll.grid()
        self._schedule_redraw()

    def apply_theme(self, theme: dict[str, str], font_tuple: tuple[str, int]) -> None:
        self.text.configure(
            bg=theme["bg"],
            fg=theme["fg"],
            insertbackground=theme["insert_bg"],
            selectbackground=theme["select_bg"],
            selectforeground=theme["select_fg"],
            font=font_tuple,
        )
        self.line_numbers.apply_style(theme["line_bg"], theme["line_fg"], font_tuple)

    def display_title(self) -> str:
        base = self.file_path.name if self.file_path else "제목 없음"
        return f"*{base}" if self.modified else base
