from __future__ import annotations
import threading
from PIL import Image, ImageDraw
import pystray


def _make_icon(enabled: bool) -> Image.Image:
    size = 64
    img  = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    bg   = (46, 160, 67) if enabled else (120, 120, 120)
    draw.ellipse([4, 4, size - 4, size - 4], fill=bg)
    # Draw a simple "TE" text indicator via rectangles (no font required)
    # Horizontal bar of T
    draw.rectangle([16, 18, 48, 24], fill="white")
    # Vertical bar of T
    draw.rectangle([28, 18, 36, 46], fill="white")
    return img


class TrayIcon:
    def __init__(self, on_show: callable, on_toggle: callable, on_quit: callable,
                 config=None):
        self._on_show   = on_show
        self._on_toggle = on_toggle
        self._on_quit   = on_quit
        self._config    = config
        self._icon: pystray.Icon | None = None

    # ── lifecycle ─────────────────────────────────────────────────────────────
    def run(self):
        enabled = self._config.is_enabled() if self._config else True
        self._icon = pystray.Icon(
            "WinTextExpander",
            _make_icon(enabled),
            "WinTextExpander",
            menu=self._build_menu(),
        )
        self._icon.run()

    def stop(self):
        if self._icon:
            self._icon.stop()

    def refresh(self):
        if not self._icon:
            return
        enabled = self._config.is_enabled() if self._config else True
        self._icon.icon  = _make_icon(enabled)
        self._icon.title = f"WinTextExpander — {'enabled' if enabled else 'disabled'}"
        self._icon.menu  = self._build_menu()

    # ── menu ──────────────────────────────────────────────────────────────────
    def _build_menu(self):
        enabled = self._config.is_enabled() if self._config else True
        toggle_label = "Disable" if enabled else "Enable"
        return pystray.Menu(
            pystray.MenuItem("Open Settings",   self._show,   default=True),
            pystray.MenuItem(toggle_label,      self._toggle),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit",            self._quit),
        )

    def _show(self, icon=None, item=None):
        self._on_show()

    def _toggle(self, icon=None, item=None):
        self._on_toggle()
        self.refresh()

    def _quit(self, icon=None, item=None):
        self._on_quit()
