"""Entry point for the Windows Python desktop text editor."""

import sys

from editor.app import MemoApp


def _enable_windows_dpi_awareness() -> None:
    """Enable High-DPI awareness on Windows so fonts render crisply."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def main() -> None:
    _enable_windows_dpi_awareness()
    app = MemoApp()
    app.mainloop()


if __name__ == "__main__":
    main()
