"""Dialogs: Find/Replace, Font & Settings, and Strict EUC-KR / Encoding Warning."""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk
from typing import Callable, Optional

from .config import ENCODINGS, ENCODING_LABELS, THEMES, EditorSettings
from .encoding_utils import ValidationResult


class FindReplaceDialog(tk.Toplevel):
    """Modeless Find & Replace dialog."""

    def __init__(
        self,
        master: tk.Tk,
        get_text_widget: Callable[[], Optional[tk.Text]],
    ) -> None:
        super().__init__(master)
        self.title("찾기 및 바꾸기")
        self.resizable(False, False)
        self.transient(master)
        self._get_text = get_text_widget

        self.find_var = tk.StringVar()
        self.replace_var = tk.StringVar()
        self.match_case_var = tk.BooleanVar(value=False)
        self.status_var = tk.StringVar(value="")

        pad = {"padx": 8, "pady": 4}

        tk.Label(self, text="찾을 내용:").grid(row=0, column=0, sticky="w", **pad)
        self.find_entry = ttk.Entry(self, textvariable=self.find_var, width=32)
        self.find_entry.grid(row=0, column=1, columnspan=2, sticky="ew", **pad)

        tk.Label(self, text="바꿀 내용:").grid(row=1, column=0, sticky="w", **pad)
        self.replace_entry = ttk.Entry(self, textvariable=self.replace_var, width=32)
        self.replace_entry.grid(row=1, column=1, columnspan=2, sticky="ew", **pad)

        ttk.Checkbutton(
            self, text="대소문자 구분", variable=self.match_case_var
        ).grid(row=2, column=1, sticky="w", **pad)

        btn_frame = ttk.Frame(self)
        btn_frame.grid(row=3, column=0, columnspan=3, pady=8, padx=8)
        ttk.Button(btn_frame, text="다음 찾기", command=self.find_next).pack(side="left", padx=3)
        ttk.Button(btn_frame, text="바꾸기", command=self.replace_one).pack(side="left", padx=3)
        ttk.Button(btn_frame, text="모두 바꾸기", command=self.replace_all).pack(side="left", padx=3)
        ttk.Button(btn_frame, text="닫기", command=self.destroy).pack(side="left", padx=3)

        ttk.Label(self, textvariable=self.status_var, foreground="#555555").grid(
            row=4, column=0, columnspan=3, sticky="w", padx=8, pady=(0, 8)
        )

        self.find_entry.focus_set()
        self.bind("<Return>", lambda _e: self.find_next())
        self.bind("<Escape>", lambda _e: self.destroy())

    def find_next(self) -> bool:
        text_w = self._get_text()
        needle = self.find_var.get()
        if not text_w or not needle:
            return False

        nocase = not self.match_case_var.get()
        start = text_w.index("insert")
        pos = text_w.search(needle, start, stopindex="end", nocase=nocase)
        if not pos:
            pos = text_w.search(needle, "1.0", stopindex=start, nocase=nocase)
        if not pos:
            self.status_var.set("일치하는 텍스트가 없습니다.")
            return False

        end_pos = f"{pos}+{len(needle)}c"
        text_w.tag_remove("sel", "1.0", "end")
        text_w.tag_add("sel", pos, end_pos)
        text_w.mark_set("insert", end_pos)
        text_w.see(pos)
        text_w.focus_set()
        self.status_var.set(f"위치: {pos}")
        return True

    def replace_one(self) -> None:
        text_w = self._get_text()
        needle = self.find_var.get()
        replacement = self.replace_var.get()
        if not text_w or not needle:
            return

        try:
            sel_text = text_w.get("sel.first", "sel.last")
        except tk.TclError:
            sel_text = ""

        match = (
            sel_text == needle
            if self.match_case_var.get()
            else sel_text.lower() == needle.lower()
        )
        if match:
            text_w.edit_separator()
            start = text_w.index("sel.first")
            text_w.delete("sel.first", "sel.last")
            text_w.insert(start, replacement)
            text_w.edit_separator()
            self.status_var.set("1건 바꾸기 완료.")
        self.find_next()

    def replace_all(self) -> None:
        text_w = self._get_text()
        needle = self.find_var.get()
        replacement = self.replace_var.get()
        if not text_w or not needle:
            return

        nocase = not self.match_case_var.get()
        count = 0
        pos = "1.0"
        text_w.edit_separator()
        while True:
            pos = text_w.search(needle, pos, stopindex="end", nocase=nocase)
            if not pos:
                break
            end_pos = f"{pos}+{len(needle)}c"
            text_w.delete(pos, end_pos)
            text_w.insert(pos, replacement)
            pos = f"{pos}+{len(replacement)}c"
            count += 1
        text_w.edit_separator()
        self.status_var.set(f"총 {count}건 바꾸기 완료.")


class EncodingWarningDialog(tk.Toplevel):
    """
    Modal dialog shown when saving with EUC-KR / CP949 encounters incompatible chars.
    Sets `self.choice` to one of: 'cancel', 'cp949', 'utf-8'.
    """

    def __init__(self, master: tk.Widget, result: ValidationResult) -> None:
        super().__init__(master)
        self.title("인코딩 호환성 경고")
        self.resizable(True, True)
        self.transient(master)
        self.grab_set()
        self.choice: str = "cancel"

        main = ttk.Frame(self, padding=12)
        main.pack(fill="both", expand=True)

        ttk.Label(
            main,
            text=result.message,
            justify="left",
            wraplength=480,
            font=("맑은 고딕", 10, "bold"),
        ).pack(anchor="w", pady=(0, 8))

        list_frame = ttk.Frame(main)
        list_frame.pack(fill="both", expand=True, pady=(0, 10))

        cols = ("pos", "char", "code", "cp949")
        tree = ttk.Treeview(list_frame, columns=cols, show="headings", height=8)
        tree.heading("pos", text="위치 (줄:열)")
        tree.heading("char", text="문자")
        tree.heading("code", text="유니코드")
        tree.heading("cp949", text="CP949 지원")
        tree.column("pos", width=95, anchor="center")
        tree.column("char", width=70, anchor="center")
        tree.column("code", width=95, anchor="center")
        tree.column("cp949", width=110, anchor="center")

        sb = ttk.Scrollbar(list_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        for issue in result.issues[:200]:
            display_char = repr(issue.char) if issue.char.isspace() else issue.char
            support = "가능 (CP949)" if issue.cp949_supported else "불가"
            tree.insert(
                "",
                "end",
                values=(f"{issue.line}:{issue.col}", display_char, issue.codepoint, support),
            )

        if len(result.issues) > 200:
            ttk.Label(
                main,
                text=f"... 외 {len(result.issues) - 200}개 문자가 더 있습니다.",
                foreground="#666666",
            ).pack(anchor="w", pady=(0, 6))

        btn_frame = ttk.Frame(main)
        btn_frame.pack(fill="x")

        ttk.Button(
            btn_frame,
            text="취소",
            command=lambda: self._select("cancel"),
        ).pack(side="right", padx=4)
        ttk.Button(
            btn_frame,
            text="UTF-8로 저장",
            command=lambda: self._select("utf-8"),
        ).pack(side="right", padx=4)
        ttk.Button(
            btn_frame,
            text="CP949로 저장",
            command=lambda: self._select("cp949"),
        ).pack(side="right", padx=4)

        self.protocol("WM_DELETE_WINDOW", lambda: self._select("cancel"))
        self.bind("<Escape>", lambda _e: self._select("cancel"))

    def _select(self, choice: str) -> None:
        self.choice = choice
        self.destroy()


class SettingsDialog(tk.Toplevel):
    """Font, theme, encoding warning, and Novelpia counter exclusion settings."""

    def __init__(
        self,
        master: tk.Tk,
        settings: EditorSettings,
        on_apply: Callable[[EditorSettings], None],
    ) -> None:
        super().__init__(master)
        self.title("환경 설정")
        self.resizable(False, False)
        self.transient(master)
        self.grab_set()
        self.settings = settings
        self.on_apply = on_apply

        pad = {"padx": 10, "pady": 6}
        body = ttk.Frame(self, padding=10)
        body.pack(fill="both", expand=True)

        # Theme
        ttk.Label(body, text="테마:").grid(row=0, column=0, sticky="w", **pad)
        self.theme_keys = list(THEMES.keys())
        theme_names = [THEMES[k]["name"] for k in self.theme_keys]
        self.theme_var = tk.StringVar(value=THEMES[settings.theme]["name"])
        ttk.Combobox(
            body, textvariable=self.theme_var, values=theme_names, state="readonly", width=24
        ).grid(row=0, column=1, sticky="ew", **pad)

        # Font family
        ttk.Label(body, text="글꼴:").grid(row=1, column=0, sticky="w", **pad)
        all_fonts = sorted(set(tkfont.families()))
        self.font_var = tk.StringVar(value=settings.font_family)
        ttk.Combobox(
            body, textvariable=self.font_var, values=all_fonts, width=24
        ).grid(row=1, column=1, sticky="ew", **pad)

        # Font size
        ttk.Label(body, text="글꼴 크기:").grid(row=2, column=0, sticky="w", **pad)
        self.size_var = tk.IntVar(value=settings.font_size)
        ttk.Spinbox(body, from_=8, to=48, textvariable=self.size_var, width=10).grid(
            row=2, column=1, sticky="w", **pad
        )

        # Default encoding
        ttk.Label(body, text="기본 인코딩:").grid(row=3, column=0, sticky="w", **pad)
        self.enc_var = tk.StringVar(value=ENCODING_LABELS[settings.default_encoding])
        ttk.Combobox(
            body,
            textvariable=self.enc_var,
            values=[ENCODING_LABELS[e] for e in ENCODINGS],
            state="readonly",
            width=24,
        ).grid(row=3, column=1, sticky="ew", **pad)

        # Strict EUC-KR warning
        self.strict_var = tk.BooleanVar(value=settings.strict_euc_kr_warning)
        ttk.Checkbutton(
            body,
            text="저장 시 엄격한 EUC-KR 호환 검사/경고",
            variable=self.strict_var,
        ).grid(row=4, column=0, columnspan=2, sticky="w", **pad)

        # Novelpia exclude characters
        ttk.Label(body, text="노벨피아 카운트 제외 문자(정규식):").grid(
            row=5, column=0, sticky="w", **pad
        )
        self.exclude_var = tk.StringVar(value=settings.novelpia_exclude_chars)
        ttk.Entry(body, textvariable=self.exclude_var, width=26).grid(
            row=5, column=1, sticky="ew", **pad
        )

        btns = ttk.Frame(body)
        btns.grid(row=6, column=0, columnspan=2, pady=(12, 4))
        ttk.Button(btns, text="적용", command=self._apply).pack(side="left", padx=6)
        ttk.Button(btns, text="취소", command=self.destroy).pack(side="left", padx=6)

    def _apply(self) -> None:
        theme_name = self.theme_var.get()
        for k, v in THEMES.items():
            if v["name"] == theme_name:
                self.settings.theme = k
                break

        self.settings.font_family = self.font_var.get().strip() or "D2Coding"
        try:
            self.settings.font_size = max(8, min(48, int(self.size_var.get())))
        except ValueError:
            pass

        enc_label = self.enc_var.get()
        for k, v in ENCODING_LABELS.items():
            if v == enc_label:
                self.settings.default_encoding = k
                break

        self.settings.strict_euc_kr_warning = self.strict_var.get()
        self.settings.novelpia_exclude_chars = self.exclude_var.get()
        self.settings.save()
        self.on_apply(self.settings)
        self.destroy()
