"""
WinTextExpander — Espanso-like text expander for Windows.

Usage:
    python main.py

Tray icon:
    - Double-click / "Open Settings" → settings window
    - "Enable / Disable"             → toggle expansion on/off
    - "Quit"                         → exit

Config is stored in %APPDATA%\\WinTextExpander\\expansions.json
"""
from __future__ import annotations
import sys
import threading
import tkinter as tk

from config   import Config
from expander import Expander
from gui      import SettingsWindow
from tray     import TrayIcon


def main():
    config   = Config()
    expander = Expander(config)

    # Tkinter must live on the main thread
    root = tk.Tk()
    root.withdraw()
    root.title("WinTextExpander")

    # Give the window a taskbar icon while it's shown
    try:
        root.iconbitmap(default="")
    except Exception:
        pass

    settings = SettingsWindow(root, config)
    tray: TrayIcon | None = None  # set below

    def show_settings():
        root.after(0, settings.show)

    def toggle():
        expander.toggle()
        root.after(0, settings._refresh if settings._win else lambda: None)
        if tray:
            tray.refresh()

    def quit_app():
        expander.stop()
        root.after(0, root.quit)

    tray = TrayIcon(show_settings, toggle, quit_app, config=config)
    settings.on_toggle = toggle  # wire refresh back

    # Keyboard listener thread (blocks until stop() called)
    t_exp = threading.Thread(target=expander.start, daemon=True, name="expander")
    t_exp.start()

    # Tray icon thread
    t_tray = threading.Thread(target=tray.run, daemon=True, name="tray")
    t_tray.start()

    # Show settings on first run so the user knows the app is running
    root.after(200, show_settings)

    root.mainloop()
    expander.stop()
    tray.stop()


if __name__ == "__main__":
    # Prevent a console window when launched via pythonw
    main()
