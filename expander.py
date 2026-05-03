from __future__ import annotations
import ctypes
import ctypes.wintypes as wintypes
import os
import threading
import time
from datetime import datetime
from pynput import keyboard as kb

# ── Win32 SendInput types ──────────────────────────────────────────────────────
INPUT_KEYBOARD   = 1
KEYEVENTF_KEYUP  = 0x0002
KEYEVENTF_UNICODE = 0x0004
VK_BACK          = 0x08
VK_RETURN        = 0x0D


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx",          wintypes.LONG),
        ("dy",          wintypes.LONG),
        ("mouseData",   wintypes.DWORD),
        ("dwFlags",     wintypes.DWORD),
        ("time",        wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk",         wintypes.WORD),
        ("wScan",       wintypes.WORD),
        ("dwFlags",     wintypes.DWORD),
        ("time",        wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg",    wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [
        ("mi", MOUSEINPUT),
        ("ki", KEYBDINPUT),
        ("hi", HARDWAREINPUT),
    ]


class INPUT(ctypes.Structure):
    _fields_ = [
        ("type",   wintypes.DWORD),
        ("_input", _INPUT_UNION),
    ]


_SendInput = ctypes.windll.user32.SendInput
_SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
_SendInput.restype  = wintypes.UINT

# ── Word separators that trigger expansion ─────────────────────────────────────
SEPARATORS = set(' \t\n.,!?;:)]}\'\"')

# ── Expander ───────────────────────────────────────────────────────────────────

class Expander:
    MAX_BUFFER = 64

    def __init__(self, config):
        self.config    = config
        self._buffer   = ""
        self._lock     = threading.Lock()
        self._listener = None
        self._expanding = False

    # ── lifecycle ──────────────────────────────────────────────────────────────
    def start(self):
        with kb.Listener(on_press=self._on_press) as self._listener:
            self._listener.join()

    def stop(self):
        if self._listener:
            self._listener.stop()

    def toggle(self):
        self.config.set_enabled(not self.config.is_enabled())

    # ── keyboard handler ───────────────────────────────────────────────────────
    def _our_window_focused(self) -> bool:
        """True when one of our own tkinter windows has focus — skip expansion."""
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        if not hwnd:
            return False
        pid = ctypes.c_ulong()
        ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        return pid.value == os.getpid()

    def _on_press(self, key):
        if self._expanding:
            return
        # Clear buffer and skip when our settings window is in focus so that
        # text typed into the GUI does not pollute the expansion buffer.
        if self._our_window_focused():
            with self._lock:
                self._buffer = ""
            return

        char = None
        is_separator = False

        try:
            if hasattr(key, "char") and key.char is not None:
                char = key.char
                is_separator = char in SEPARATORS
            elif key == kb.Key.space:
                char = " "
                is_separator = True
            elif key == kb.Key.enter:
                char = "\n"
                is_separator = True
            elif key == kb.Key.tab:
                char = "\t"
                is_separator = True
            elif key == kb.Key.backspace:
                with self._lock:
                    self._buffer = self._buffer[:-1]
                return
            else:
                # Arrow / function / modifier key — reset buffer
                with self._lock:
                    self._buffer = ""
                return
        except Exception:
            return

        with self._lock:
            self._buffer += char
            if len(self._buffer) > self.MAX_BUFFER:
                self._buffer = self._buffer[-self.MAX_BUFFER:]
            current = self._buffer

        if self.config.is_enabled() and is_separator:
            # Check the text typed BEFORE the separator
            self._check_and_expand(current[:-1], sep_char=char)

    # ── trigger matching ───────────────────────────────────────────────────────
    def _check_and_expand(self, text_before_sep: str, sep_char: str):
        trigger, expansion = self._find_trigger(text_before_sep)
        if not trigger:
            return
        expansion = self._resolve_variables(expansion)
        threading.Thread(
            target=self._do_expand,
            args=(trigger, expansion, sep_char),
            daemon=True,
        ).start()

    def _find_trigger(self, text: str):
        for trigger, expansion in self.config.get_expansions().items():
            if not text.endswith(trigger):
                continue
            prefix = text[: len(text) - len(trigger)]
            # Word boundary: nothing before, or a non-word char before
            if not prefix or prefix[-1] in SEPARATORS:
                return trigger, expansion
        return None, None

    @staticmethod
    def _resolve_variables(text: str) -> str:
        now = datetime.now()
        text = text.replace("{{date}}",     now.strftime("%Y-%m-%d"))
        text = text.replace("{{time}}",     now.strftime("%H:%M"))
        text = text.replace("{{datetime}}", now.strftime("%Y-%m-%d %H:%M"))
        return text

    # ── actual expansion ───────────────────────────────────────────────────────
    def _do_expand(self, trigger: str, expansion: str, sep_char: str):
        self._expanding = True
        try:
            time.sleep(0.05)

            with self._lock:
                self._buffer = ""

            # Delete: trigger chars + separator
            self._send_backspaces(len(trigger) + 1)
            time.sleep(0.02)

            # Type expansion
            self._send_string(expansion)

            # Re-add separator (space / tab; skip enter so user controls line breaks)
            if sep_char in (" ", "\t"):
                self._send_string(sep_char)

            # Wait for all synthetic SendInput events to be drained by the
            # pynput hook before releasing _expanding, otherwise the expansion
            # text itself gets appended to the buffer.
            time.sleep(0.08)

        finally:
            with self._lock:
                self._buffer = ""
            self._expanding = False

    # ── SendInput helpers ──────────────────────────────────────────────────────
    @staticmethod
    def _make_key_inputs(vk: int, scan: int, flags_down: int, flags_up: int):
        ki_down = KEYBDINPUT(wVk=vk, wScan=scan, dwFlags=flags_down,  time=0, dwExtraInfo=0)
        ki_up   = KEYBDINPUT(wVk=vk, wScan=scan, dwFlags=flags_up,    time=0, dwExtraInfo=0)
        return (
            INPUT(type=INPUT_KEYBOARD, _input=_INPUT_UNION(ki=ki_down)),
            INPUT(type=INPUT_KEYBOARD, _input=_INPUT_UNION(ki=ki_up)),
        )

    def _send_backspaces(self, count: int):
        if count <= 0:
            return
        pairs = [self._make_key_inputs(VK_BACK, 0, 0, KEYEVENTF_KEYUP)
                 for _ in range(count)]
        inputs = [inp for pair in pairs for inp in pair]
        arr = (INPUT * len(inputs))(*inputs)
        _SendInput(len(inputs), arr, ctypes.sizeof(INPUT))

    def _send_string(self, text: str):
        inputs = []
        for ch in text:
            if ch == "\n":
                pair = self._make_key_inputs(VK_RETURN, 0, 0, KEYEVENTF_KEYUP)
            else:
                scan = ord(ch)
                pair = self._make_key_inputs(
                    0, scan,
                    KEYEVENTF_UNICODE,
                    KEYEVENTF_UNICODE | KEYEVENTF_KEYUP,
                )
            inputs.extend(pair)
        if not inputs:
            return
        arr = (INPUT * len(inputs))(*inputs)
        _SendInput(len(inputs), arr, ctypes.sizeof(INPUT))
