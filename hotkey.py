# -*- coding: utf-8 -*-
"""全域錄影快捷鍵 (Windows RegisterHotKey)。

在背景執行緒註冊系統級快捷鍵,註冊後即使程式沒有焦點、
主視窗隱藏也有效。按下時只呼叫 on_press(應為執行緒安全的小動作,
例如設定 threading.Event),由 GUI 端輪詢取用,避免跨執行緒操作 Tk。

快捷鍵字串格式(設定檔 key "hotkey"):
    "ctrl+alt+r"、"ctrl+shift+f9"、"f9"
    modifier: ctrl | alt | shift | win(可組合,字母不分大小寫)
    key:      A-Z、0-9、F1-F24
"""
from __future__ import annotations

import ctypes
import threading

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

WM_HOTKEY = 0x0312
WM_QUIT = 0x0012

DEFAULT_SPEC = "ctrl+alt+r"

_MOD_NAMES = {
    "ctrl": MOD_CONTROL, "control": MOD_CONTROL,
    "alt": MOD_ALT,
    "shift": MOD_SHIFT,
    "win": MOD_WIN, "super": MOD_WIN, "cmd": MOD_WIN,
}
_MOD_ORDER = (MOD_CONTROL, MOD_ALT, MOD_SHIFT, MOD_WIN)
_MOD_LABELS = {MOD_CONTROL: "Ctrl", MOD_ALT: "Alt",
               MOD_SHIFT: "Shift", MOD_WIN: "Win"}


class _POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class _MSG(ctypes.Structure):
    _fields_ = [("hwnd", ctypes.c_void_p), ("message", ctypes.c_uint),
                ("wParam", ctypes.c_size_t), ("lParam", ctypes.c_ssize_t),
                ("time", ctypes.c_uint), ("pt", _POINT),
                ("lPrivate", ctypes.c_uint)]


def _vk(key: str) -> int | None:
    """字串 -> Windows virtual-key code。"""
    if len(key) == 1 and "a" <= key <= "z":
        return ord(key.upper())
    if len(key) == 1 and key.isdigit():
        return ord(key)
    if key.startswith("f") and key[1:].isdigit():
        n = int(key[1:])
        if 1 <= n <= 24:
            return 0x70 + n - 1
    return None


def _vk_name(vk: int) -> str:
    if 0x70 <= vk <= 0x87:
        return f"F{vk - 0x70 + 1}"
    return chr(vk)


def parse(spec: str) -> tuple[int, int] | None:
    """'ctrl+alt+r' -> (modifiers, virtual-key);格式錯誤回傳 None。"""
    parts = [p.strip().lower() for p in str(spec).split("+") if p.strip()]
    if not parts:
        return None
    mods = 0
    for part in parts[:-1]:
        if part not in _MOD_NAMES:
            return None
        mods |= _MOD_NAMES[part]
    vk = _vk(parts[-1])
    if vk is None:
        return None
    if mods == 0 and vk < 0x70:      # 單一按鍵只允許 F1-F24
        return None
    return mods, vk


def display(spec: str) -> str:
    """正規化顯示:'ctrl+alt+r' -> 'Ctrl+Alt+R'。"""
    parsed = parse(spec)
    if parsed is None:
        return str(spec).strip()
    mods, vk = parsed
    parts = [_MOD_LABELS[bit] for bit in _MOD_ORDER if mods & bit]
    parts.append(_vk_name(vk))
    return "+".join(parts)


class GlobalHotkey:
    """在背景執行緒註冊並等待 RegisterHotKey 訊息。"""

    def __init__(self, spec: str, on_press):
        self.spec = spec
        self.on_press = on_press
        self.ok = False
        self._thread: threading.Thread | None = None
        self._tid = 0
        self._ready = threading.Event()

    def start(self) -> bool:
        """註冊快捷鍵(最多等 1 秒);成功回傳 True。"""
        parsed = parse(self.spec)
        if parsed is None:
            return False
        self._thread = threading.Thread(target=self._run, args=(parsed,),
                                        name="hotkey", daemon=True)
        self._thread.start()
        self._ready.wait(timeout=1.0)
        return self.ok

    def _run(self, parsed: tuple[int, int]) -> None:
        mods, vk = parsed
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        self._tid = kernel32.GetCurrentThreadId()
        try:
            self.ok = bool(user32.RegisterHotKey(
                None, 1, mods | MOD_NOREPEAT, vk))
            self._ready.set()
            if not self.ok:
                return
            msg = _MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == WM_HOTKEY:
                    try:
                        self.on_press()
                    except Exception:
                        pass
            user32.UnregisterHotKey(None, 1)
        finally:
            self._ready.set()

    def stop(self) -> None:
        """解除註冊並結束背景執行緒。"""
        if self._thread is None or not self._thread.is_alive():
            return
        if self._tid:
            ctypes.windll.user32.PostThreadMessageW(self._tid, WM_QUIT, 0, 0)
        self._thread.join(timeout=1.0)
        self._thread = None
        self.ok = False
