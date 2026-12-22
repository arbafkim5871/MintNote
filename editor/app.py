"""Main Tkinter desktop text editor application."""

from __future__ import annotations

import datetime
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Optional

from .config import (
    APP_TITLE,
    ENCODINGS,
    ENCODING_LABELS,
    THEMES,
    EditorSettings,
    resolve_font_family,
)
from .dialogs import EncodingWarningDialog, FindReplaceDialog, SettingsDialog
from .encoding_utils import (
    detect_and_read,
    read_with_encoding,
    save_text_file,
    validate_for_save,
)
from .tab_editor import TabEditor
from .text_utils import (
    collapse_blank_lines,
    count_characters,
    remove_all_blank_lines,
    strip_lines,
)


class MemoApp(tk.Tk):
    """Main desktop editor window."""

    def __init__(self, settings: Optional[EditorSettings] = None) -> None:
        super().__init__()
        self.settings = settings if settings is not None else EditorSettings.load()
        self.resolved_font = resolve_font_family(self.settings.font_family)

        self.title(APP_TITLE)
        self.geometry("1020x680")
        self.minsize(640, 420)

        self._find_dialog: Optional[FindReplaceDialog] = None

        self._build_ui()
        self._build_menu()
        self._bind_shortcuts()

        # Open an initial empty tab
        self.new_tab()
        self.apply_settings(self.settings)

        self.protocol("WM_DELETE_WINDOW", self._on_close_app)

    def _setup_closable_notebook_style(self) -> None:
        """Add a crisp 'x' close button element to each ttk.Notebook tab."""
        self._close_img = tk.PhotoImage(width=14, height=14)
        # Draw a clean diagonal 'X' in dark gray
        color = "#555555"
        for i in range(4, 11):
            self._close_img.put(color, to=(i, i))
            self._close_img.put(color, to=(i, 14 - i))
            self._close_img.put(color, to=(i, min(13, i + 1)))
            self._close_img.put(color, to=(i, max(0, 13 - i)))

        style = ttk.Style(self)
        if "close" not in style.element_names():
            style.element_create(
                "close",
                "image",
                self._close_img,
                ("active", self._close_img),
                ("pressed", self._close_img),
                border=4,
                sticky="",
            )
        style.layout(
            "Closable.TNotebook.Tab",
            [
                (
                    "Notebook.tab",
                    {
                        "sticky": "nswe",
                        "children": [
                            (
                                "Notebook.padding",
                                {
                                    "side": "top",
                                    "sticky": "nswe",
                                    "children": [
                                        (
                                            "Notebook.focus",
                                            {
                                                "side": "top",
                                                "sticky": "nswe",
                                                "children": [
                                                    (
                                                        "Notebook.label",
                                                        {"side": "left", "sticky": ""},
                                                    ),
                                                    (
                                                        "close",
                                                        {"side": "left", "sticky": ""},
                                                    ),
                                                ],
                                            },
                                        )
                                    ],
                                },
                            )
                        ],
                    },
                )
            ],
        )
        style.configure("Closable.TNotebook.Tab", font=("맑은 고딕", 9), padding=(10, 4))

    def _on_tab_click(self, event: tk.Event) -> Optional[str]:
        element = self.notebook.identify(event.x, event.y)
        if "close" in element:
            try:
                index = self.notebook.index(f"@{event.x},{event.y}")
            except tk.TclError:
                return None
            tab_id = self.notebook.tabs()[index]
            tab: TabEditor = self.nametowidget(tab_id)  # type: ignore[assignment]
            self.close_tab(tab)
            return "break"
        return None

    def _build_ui(self) -> None:
        self._setup_closable_notebook_style()
        self.notebook = ttk.Notebook(self, style="Closable.TNotebook")
        self.notebook.pack(fill="both", expand=True)
        self.notebook.bind("<<NotebookTabChanged>>", lambda _e: self._update_status())
        self.notebook.bind("<ButtonPress-1>", self._on_tab_click, add="+")

        # Bottom status bar
        self.status_frame = tk.Frame(self, height=26)
        self.status_frame.pack(fill="x", side="bottom")

        self.lbl_novelpia = tk.Label(self.status_frame, anchor="w", padx=10)
        self.lbl_novelpia.pack(side="left")

        self.lbl_counts = tk.Label(self.status_frame, anchor="w", padx=10)
        self.lbl_counts.pack(side="left")

        self.lbl_font = tk.Label(self.status_frame, anchor="e", padx=10)
        self.lbl_font.pack(side="right")

        self.enc_menubutton = tk.Menubutton(self.status_frame, text="UTF-8", relief="flat", padx=10)
        self.enc_menu = tk.Menu(self.enc_menubutton, tearoff=0)
        for enc in ENCODINGS:
            self.enc_menu.add_command(
                label=ENCODING_LABELS[enc],
                command=lambda e=enc: self.set_current_encoding(e),
            )
        self.enc_menubutton.configure(menu=self.enc_menu)
        self.enc_menubutton.pack(side="right")

        self.lbl_cursor = tk.Label(self.status_frame, anchor="e", padx=10)
        self.lbl_cursor.pack(side="right")

    def _build_menu(self) -> None:
        menubar = tk.Menu(self)
        self.configure(menu=menubar)

        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="새 탭", accelerator="Ctrl+N", command=self.new_tab)
        file_menu.add_command(label="열기...", accelerator="Ctrl+O", command=self.open_file)
        file_menu.add_command(label="저장", accelerator="Ctrl+S", command=self.save_file)
        file_menu.add_command(
            label="다른 이름으로 저장...", accelerator="Ctrl+Shift+S", command=self.save_file_as
        )
        file_menu.add_separator()
        file_menu.add_command(label="현재 탭 닫기", accelerator="Ctrl+W", command=self.close_current_tab)
        file_menu.add_separator()
        file_menu.add_command(label="끝내기", command=self._on_close_app)
        menubar.add_cascade(label="파일", menu=file_menu)

        # Edit menu
        edit_menu = tk.Menu(menubar, tearoff=0)
        edit_menu.add_command(label="실행 취소", accelerator="Ctrl+Z", command=self.edit_undo)
        edit_menu.add_command(label="다시 실행", accelerator="Ctrl+Y", command=self.edit_redo)
        edit_menu.add_separator()
        edit_menu.add_command(label="잘라내기", accelerator="Ctrl+X", command=lambda: self._event("<<Cut>>"))
        edit_menu.add_command(label="복사", accelerator="Ctrl+C", command=lambda: self._event("<<Copy>>"))
        edit_menu.add_command(label="붙여넣기", accelerator="Ctrl+V", command=lambda: self._event("<<Paste>>"))
        edit_menu.add_command(label="모두 선택", accelerator="Ctrl+A", command=self.select_all)
        edit_menu.add_separator()
        edit_menu.add_command(label="찾기/바꾸기...", accelerator="Ctrl+F", command=self.open_find_replace)
        edit_menu.add_command(label="현재 날짜/시간 삽입", accelerator="F5", command=self.insert_datetime)
        menubar.add_cascade(label="편집", menu=edit_menu)

        # Tools menu (Text cleanup)
        tools_menu = tk.Menu(menubar, tearoff=0)
        tools_menu.add_command(
            label="각 줄 앞뒤 공백 제거",
            accelerator="Ctrl+Shift+T",
            command=self.cleanup_strip_lines,
        )
        tools_menu.add_command(
            label="연속 빈 행 병합 (1줄로)",
            accelerator="Ctrl+Shift+B",
            command=self.cleanup_collapse_blank_lines,
        )
        tools_menu.add_command(
            label="모든 빈 행 제거",
            accelerator="Ctrl+Shift+R",
            command=self.cleanup_remove_blank_lines,
        )
        menubar.add_cascade(label="정리", menu=tools_menu)

        # Encoding menu
        enc_menu = tk.Menu(menubar, tearoff=0)
        for enc in ENCODINGS:
            enc_menu.add_command(
                label=f"{ENCODING_LABELS[enc]} (현재 탭 설정)",
                command=lambda e=enc: self.set_current_encoding(e),
            )
        enc_menu.add_separator()
        for enc in ENCODINGS:
            enc_menu.add_command(
                label=f"{ENCODING_LABELS[enc]}로 다시 열기",
                command=lambda e=enc: self.reopen_with_encoding(e),
            )
        menubar.add_cascade(label="인코딩", menu=enc_menu)

        # View menu
        view_menu = tk.Menu(menubar, tearoff=0)
        self.wrap_var = tk.BooleanVar(value=self.settings.word_wrap)
        view_menu.add_checkbutton(
            label="자동 줄 바꿈",
            variable=self.wrap_var,
            command=self.toggle_word_wrap,
        )
        view_menu.add_separator()
        for key, theme in THEMES.items():
            view_menu.add_command(
                label=f"테마: {theme['name']}",
                command=lambda k=key: self.set_theme(k),
            )
        view_menu.add_separator()
        view_menu.add_command(label="환경 설정 (글꼴/인코딩 경고)...", command=self.open_settings)
        menubar.add_cascade(label="보기", menu=view_menu)

    def _bind_shortcuts(self) -> None:
        self.bind_all("<Control-n>", lambda _e: self.new_tab())
        self.bind_all("<Control-o>", lambda _e: self.open_file())
        self.bind_all("<Control-s>", lambda _e: self.save_file())
        self.bind_all("<Control-S>", lambda _e: self.save_file_as())
        self.bind_all("<Control-w>", lambda _e: self.close_current_tab())
        self.bind_all("<Control-f>", lambda _e: self.open_find_replace())
        self.bind_all("<Control-h>", lambda _e: self.open_find_replace())
        self.bind_all("<Control-a>", lambda _e: (self.select_all(), "break")[1])
        self.bind_all("<F5>", lambda _e: self.insert_datetime())
        self.bind_all("<Control-T>", lambda _e: self.cleanup_strip_lines())
        self.bind_all("<Control-B>", lambda _e: self.cleanup_collapse_blank_lines())
        self.bind_all("<Control-R>", lambda _e: self.cleanup_remove_blank_lines())

    def current_tab(self) -> Optional[TabEditor]:
        sel = self.notebook.select()
        if not sel:
            return None
        return self.nametowidget(sel)  # type: ignore[return-value]

    def _update_tab_title(self, tab: TabEditor) -> None:
        try:
            self.notebook.tab(tab, text=tab.display_title())
        except tk.TclError:
            pass

    def _on_tab_change(self) -> None:
        tab = self.current_tab()
        if tab:
            self._update_tab_title(tab)
        self._update_status()

    def _update_status(self) -> None:
        tab = self.current_tab()
        if not tab:
            return
        self._update_tab_title(tab)

        content = tab.get_text()
        counts = count_characters(content, self.settings.novelpia_exclude_chars)
        self.lbl_novelpia.configure(text=f"노벨피아: {counts.novelpia:,}자")
        self.lbl_counts.configure(
            text=f"공백 포함: {counts.total_with_spaces:,}자  |  공백 제외: {counts.without_spaces:,}자"
        )
        pos = tab.text.index("insert")
        line, col = pos.split(".")
        self.lbl_cursor.configure(text=f"줄 {line}, 열 {int(col) + 1}")
        self.enc_menubutton.configure(text=ENCODING_LABELS.get(tab.encoding, tab.encoding))
        self.lbl_font.configure(text=f"{self.resolved_font} {self.settings.font_size}pt")

    def apply_settings(self, settings: EditorSettings) -> None:
        self.settings = settings
        self.resolved_font = resolve_font_family(settings.font_family)
        theme = THEMES.get(settings.theme, THEMES["eye_comfort"])
        font_tuple = (self.resolved_font, settings.font_size)

        ui_font = ("맑은 고딕", 9)
        ui_font_bold = ("맑은 고딕", 9, "bold")
        self.status_frame.configure(bg=theme["status_bg"])
        self.lbl_novelpia.configure(
            bg=theme["status_bg"],
            fg=theme["accent_fg"],
            font=ui_font_bold,
        )
        for lbl in (self.lbl_counts, self.lbl_cursor, self.lbl_font):
            lbl.configure(bg=theme["status_bg"], fg=theme["status_fg"], font=ui_font)
        self.enc_menubutton.configure(
            bg=theme["status_bg"],
            fg=theme["status_fg"],
            activebackground=theme["select_bg"],
            activeforeground=theme["select_fg"],
            font=ui_font,
        )

        self.wrap_var.set(settings.word_wrap)
        for tab_id in self.notebook.tabs():
            tab: TabEditor = self.nametowidget(tab_id)  # type: ignore[assignment]
            tab.apply_theme(theme, font_tuple)
            tab.set_word_wrap(settings.word_wrap)

        self._update_status()

    def set_theme(self, theme_key: str) -> None:
        self.settings.theme = theme_key
        self.settings.save()
        self.apply_settings(self.settings)

    def toggle_word_wrap(self) -> None:
        self.settings.word_wrap = self.wrap_var.get()
        self.settings.save()
        for tab_id in self.notebook.tabs():
            tab: TabEditor = self.nametowidget(tab_id)  # type: ignore[assignment]
            tab.set_word_wrap(self.settings.word_wrap)

    def new_tab(self, content: str = "", path: Optional[Path] = None, encoding: Optional[str] = None) -> TabEditor:
        enc = encoding or self.settings.default_encoding
        tab = TabEditor(
            self.notebook,
            encoding=enc,
            word_wrap=self.settings.word_wrap,
            on_change=self._on_tab_change,
        )
        tab.file_path = path
        tab.set_text(content, mark_clean=True)
        theme = THEMES.get(self.settings.theme, THEMES["eye_comfort"])
        tab.apply_theme(theme, (self.resolved_font, self.settings.font_size))

        self.notebook.add(tab, text=tab.display_title())
        self.notebook.select(tab)
        tab.text.focus_set()
        self._update_status()
        return tab

    def open_file(self, path_override: Optional[Path] = None) -> None:
        if path_override is None:
            filename = filedialog.askopenfilename(
                title="파일 열기",
                filetypes=[("텍스트 파일", "*.txt *.md *.log *.csv *.py"), ("모든 파일", "*.*")],
            )
            if not filename:
                return
            path = Path(filename)
        else:
            path = path_override

        try:
            content, detected_enc = detect_and_read(path)
        except OSError as exc:
            messagebox.showerror("파일 열기 오류", f"파일을 열 수 없습니다:\n{exc}")
            return

        self.new_tab(content=content, path=path, encoding=detected_enc)

    def reopen_with_encoding(self, encoding: str) -> None:
        tab = self.current_tab()
        if not tab or not tab.file_path:
            if tab:
                tab.encoding = encoding
                self._update_status()
            return
        if tab.modified:
            if not messagebox.askyesno("다시 열기", "저장하지 않은 변경 사항이 사라집니다. 계속할까요?"):
                return
        try:
            content = read_with_encoding(tab.file_path, encoding)
            tab.encoding = encoding
            tab.set_text(content, mark_clean=True)
            self._update_status()
        except OSError as exc:
            messagebox.showerror("파일 열기 오류", str(exc))

    def set_current_encoding(self, encoding: str) -> None:
        tab = self.current_tab()
        if not tab:
            return
        tab.encoding = encoding
        self._update_status()

    def _perform_save(self, tab: TabEditor, target_path: Path, target_encoding: str) -> bool:
        content = tab.get_text()
        result = validate_for_save(
            content,
            target_encoding,
            strict_euc_kr_warning=self.settings.strict_euc_kr_warning,
        )
        if not result.ok:
            dlg = EncodingWarningDialog(self, result)
            self.wait_window(dlg)
            if dlg.choice == "cancel":
                return False
            target_encoding = dlg.choice

        try:
            save_text_file(target_path, content, target_encoding)
        except (OSError, UnicodeEncodeError) as exc:
            messagebox.showerror("저장 오류", f"파일 저장에 실패했습니다:\n{exc}")
            return False

        tab.file_path = target_path
        tab.encoding = target_encoding
        tab.modified = False
        self._update_status()
        return True

    def save_file(self) -> bool:
        tab = self.current_tab()
        if not tab:
            return False
        if tab.file_path is None:
            return self.save_file_as()
        return self._perform_save(tab, tab.file_path, tab.encoding)

    def save_file_as(self) -> bool:
        tab = self.current_tab()
        if not tab:
            return False
        filename = filedialog.asksaveasfilename(
            title="다른 이름으로 저장",
            defaultextension=".txt",
            initialfile=tab.file_path.name if tab.file_path else "제목 없음.txt",
            filetypes=[("텍스트 파일", "*.txt *.md"), ("모든 파일", "*.*")],
        )
        if not filename:
            return False
        return self._perform_save(tab, Path(filename), tab.encoding)

    def close_tab(self, tab: TabEditor) -> None:
        self.notebook.select(tab)
        if tab.modified:
            ans = messagebox.askyesnocancel(
                "저장 확인",
                f"'{tab.display_title().lstrip('*')}'의 변경 사항을 저장하시겠습니까?",
            )
            if ans is None:
                return
            if ans and not self.save_file():
                return
        self.notebook.forget(tab)
        tab.destroy()
        if not self.notebook.tabs():
            self.new_tab()
        self._update_status()

    def close_current_tab(self) -> None:
        tab = self.current_tab()
        if tab:
            self.close_tab(tab)

    def _on_close_app(self) -> None:
        for tab_id in list(self.notebook.tabs()):
            tab: TabEditor = self.nametowidget(tab_id)  # type: ignore[assignment]
            self.notebook.select(tab)
            if tab.modified:
                ans = messagebox.askyesnocancel(
                    "저장 확인",
                    f"'{tab.display_title().lstrip('*')}'의 변경 사항을 저장하시겠습니까?",
                )
                if ans is None:
                    return
                if ans and not self.save_file():
                    return
        self.destroy()

    def _event(self, seq: str) -> None:
        tab = self.current_tab()
        if tab:
            tab.text.event_generate(seq)

    def edit_undo(self) -> None:
        tab = self.current_tab()
        if not tab:
            return
        try:
            tab.text.edit_undo()
            self._update_status()
        except tk.TclError:
            pass

    def edit_redo(self) -> None:
        tab = self.current_tab()
        if not tab:
            return
        try:
            tab.text.edit_redo()
            self._update_status()
        except tk.TclError:
            pass

    def select_all(self) -> None:
        tab = self.current_tab()
        if tab:
            tab.text.tag_add("sel", "1.0", "end-1c")
            tab.text.mark_set("insert", "end-1c")

    def insert_datetime(self) -> None:
        tab = self.current_tab()
        if tab:
            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            tab.text.insert("insert", now)
            self._update_status()

    def open_find_replace(self) -> None:
        if self._find_dialog and self._find_dialog.winfo_exists():
            self._find_dialog.lift()
            self._find_dialog.find_entry.focus_set()
            return
        self._find_dialog = FindReplaceDialog(
            self,
            get_text_widget=lambda: self.current_tab().text if self.current_tab() else None,
        )

    def open_settings(self) -> None:
        SettingsDialog(self, self.settings, on_apply=self.apply_settings)

    def cleanup_strip_lines(self) -> None:
        tab = self.current_tab()
        if tab:
            tab.replace_all_with_undo(strip_lines(tab.get_text()))

    def cleanup_collapse_blank_lines(self) -> None:
        tab = self.current_tab()
        if tab:
            tab.replace_all_with_undo(collapse_blank_lines(tab.get_text()))

    def cleanup_remove_blank_lines(self) -> None:
        tab = self.current_tab()
        if tab:
            tab.replace_all_with_undo(remove_all_blank_lines(tab.get_text()))
