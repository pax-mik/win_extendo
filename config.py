from __future__ import annotations
import json
import os
from pathlib import Path
from threading import Lock

DEFAULT_EXPANSIONS = {
    ":date":     "{{date}}",
    ":time":     "{{time}}",
    ":datetime": "{{datetime}}",
    "teh":       "the",
    "btw":       "by the way",
    "omw":       "on my way",
    "afaik":     "as far as I know",
    ":sig":      "Best regards,\nYour Name",
}


class Config:
    def __init__(self):
        self._lock = Lock()
        self.config_dir = Path(os.environ.get("APPDATA", Path.home())) / "WinTextExpander"
        self.config_file = self.config_dir / "expansions.json"
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self._expansions: dict[str, str] = {}
        self._settings: dict = {}
        self.load()

    # ------------------------------------------------------------------
    def load(self):
        with self._lock:
            if self.config_file.exists():
                try:
                    with open(self.config_file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    self._expansions = data.get("expansions", {})
                    self._settings = data.get("settings", {"enabled": True})
                except Exception:
                    self._reset_defaults()
            else:
                self._reset_defaults()
                self._save_unlocked()

    def _reset_defaults(self):
        self._expansions = dict(DEFAULT_EXPANSIONS)
        self._settings = {"enabled": True, "startup": False}

    def save(self):
        with self._lock:
            self._save_unlocked()

    def _save_unlocked(self):
        data = {"expansions": self._expansions, "settings": self._settings}
        with open(self.config_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    # ------------------------------------------------------------------
    def get_expansions(self) -> dict[str, str]:
        with self._lock:
            return dict(self._expansions)

    def add_or_update(self, trigger: str, text: str):
        with self._lock:
            self._expansions[trigger] = text
            self._save_unlocked()

    def remove(self, trigger: str):
        with self._lock:
            self._expansions.pop(trigger, None)
            self._save_unlocked()

    def rename_and_update(self, old_trigger: str, new_trigger: str, text: str):
        with self._lock:
            self._expansions.pop(old_trigger, None)
            self._expansions[new_trigger] = text
            self._save_unlocked()

    # ------------------------------------------------------------------
    def is_enabled(self) -> bool:
        with self._lock:
            return bool(self._settings.get("enabled", True))

    def set_enabled(self, value: bool):
        with self._lock:
            self._settings["enabled"] = value
            self._save_unlocked()

    def get_startup(self) -> bool:
        with self._lock:
            return bool(self._settings.get("startup", False))

    def set_startup(self, value: bool):
        with self._lock:
            self._settings["startup"] = value
            self._save_unlocked()
        self._apply_startup(value)

    @staticmethod
    def _apply_startup(enable: bool):
        import winreg
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        app_name = "WinTextExpander"
        exe = str(Path(os.path.abspath(__file__)).parent / "run.bat")
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0,
                                 winreg.KEY_SET_VALUE)
            if enable:
                winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, f'"{exe}"')
            else:
                try:
                    winreg.DeleteValue(key, app_name)
                except FileNotFoundError:
                    pass
            winreg.CloseKey(key)
        except Exception:
            pass

    @property
    def config_path(self) -> str:
        return str(self.config_file)
