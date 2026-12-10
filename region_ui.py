# -*- coding: utf-8 -*-
"""全螢幕框選錄影區域 + 錄影範圍虛線提示框。

框選介面(兩層視窗):
  - 底層 dim : 半透明黑色遮罩 (-alpha + -transparentcolor 同時生效),
               整個螢幕都「看得到」,拖曳出的選取區完全穿透顯示原畫面。
  - 上層 chrome: 不套 alpha 的亮色層,只畫提示文字、十字線、選取框線,
               保持清晰銳利。
錄影範圍框(RegionOutline):
  - 選完區域後顯示在錄影區四周的綠色虛線框,錄影期間持續保留。
  - 貼齊螢幕邊緣時框線夾在螢幕內,並以 SetWindowDisplayAffinity
    排除於擷取畫面之外,因此永遠不會被錄進影片。
  - WS_EX_TRANSPARENT 完全滑鼠穿透,不影響任何操作。
"""
from __future__ import annotations

import ctypes

from i18n import t, ui_font
from recorder import Region

MASK = "#ff00ff"       # 穿透色 (Windows transparentcolor)
DIM = "#000000"        # 遮罩底色
ALPHA = 0.45           # 遮罩強度:0.45 = 底下畫面保持清晰可見
ACCENT = "#00e676"     # 選取框 / 範圍框顏色
MIN_SIZE = 32

_GWL_EXSTYLE = -20
_WS_EX_TRANSPARENT = 0x00000020
_WS_EX_TOOLWINDOW = 0x00000080
_WS_EX_NOACTIVATE = 0x08000000

_SWP_NOSIZE = 0x0001
_SWP_NOACTIVATE = 0x0010
_SWP_SHOWWINDOW = 0x0040
_HWND_TOPMOST = -1
_WDA_EXCLUDEFROMCAPTURE = 0x00000011


class _POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


def virtual_screen() -> tuple[int, int, int, int]:
    """回傳 (left, top, width, height),涵蓋所有螢幕。"""
    u = ctypes.windll.user32
    return (u.GetSystemMetrics(76), u.GetSystemMetrics(77),
            u.GetSystemMetrics(78), u.GetSystemMetrics(79))


def _cursor_pos() -> tuple[int, int] | None:
    """滑鼠指標位置(實像素,螢幕座標)。"""
    pt = _POINT()
    if ctypes.windll.user32.GetCursorPos(ctypes.byref(pt)):
        return pt.x, pt.y
    return None


def _move(win, left: int, top: int) -> None:
    """把視窗移到絕對座標 (left, top)。

    Tk 的 geometry 字串沿用 X11 語意:「+x」是絕對座標,但「-x」代表
    距螢幕右緣 x 像素,不是絕對負座標 -> 多螢幕(虛擬桌面在負座標)
    時會放錯位置。直接呼叫 SetWindowPos 才能精準貼齊螢幕邊緣。
    """
    user32 = ctypes.windll.user32
    hwnd = user32.GetParent(win.winfo_id()) or win.winfo_id()
    user32.SetWindowPos(ctypes.c_void_p(hwnd), ctypes.c_void_p(_HWND_TOPMOST),
                        int(left), int(top), 0, 0,
                        _SWP_NOSIZE | _SWP_NOACTIVATE | _SWP_SHOWWINDOW)


def exclude_from_capture(win) -> bool:
    """讓視窗不出現在螢幕錄影/截圖中(Windows 10 2004+);失敗回傳 False。

    畫面上仍然看得到,只是擷取畫面時會被排除 -> 提示框線可以貼齊
    錄影區邊緣甚至疊在錄影區內,也不會被錄進影片。
    """
    user32 = ctypes.windll.user32
    hwnd = user32.GetParent(win.winfo_id()) or win.winfo_id()
    try:
        return bool(user32.SetWindowDisplayAffinity(
            ctypes.c_void_p(hwnd), _WDA_EXCLUDEFROMCAPTURE))
    except Exception:
        return False


def _set_click_through(win) -> None:
    """設定視窗樣式:滑鼠完全穿透、不搶焦點、不出現在工作列。"""
    user32 = ctypes.windll.user32
    for hwnd in (win.winfo_id(), user32.GetParent(win.winfo_id())):
        if not hwnd:
            continue
        style = user32.GetWindowLongW(hwnd, _GWL_EXSTYLE)
        user32.SetWindowLongW(
            hwnd, _GWL_EXSTYLE,
            style | _WS_EX_TRANSPARENT | _WS_EX_TOOLWINDOW | _WS_EX_NOACTIVATE)


# ---------------------------------------------------------------- 框選介面

def select_region(on_done, on_cancel=None) -> None:
    """開啟框選介面;完成時 on_done(Region),取消時 on_cancel()。"""
    import tkinter as tk

    vs_left, vs_top, vs_w, vs_h = virtual_screen()
    state = {"start": None}

    # ---- 底層:半透明遮罩(可看見整個螢幕),選取區穿透
    dim = tk.Toplevel()
    dim.overrideredirect(True)
    dim.attributes("-topmost", True)
    dim.attributes("-transparentcolor", MASK)   # 順序:先 colorkey
    dim.attributes("-alpha", ALPHA)             # 再 alpha -> 兩者同時生效
    dim.geometry(f"{vs_w}x{vs_h}")
    dcanvas = tk.Canvas(dim, bg=DIM, highlightthickness=0, cursor="crosshair")
    dcanvas.pack(fill="both", expand=True)

    # ---- 上層:亮色 chrome(提示文字 / 十字線 / 選取框),不套 alpha
    chrome = tk.Toplevel()
    chrome.overrideredirect(True)
    chrome.attributes("-topmost", True)
    chrome.attributes("-transparentcolor", MASK)
    chrome.geometry(f"{vs_w}x{vs_h}")
    ccanvas = tk.Canvas(chrome, bg=MASK, highlightthickness=0,
                        cursor="crosshair")
    ccanvas.pack(fill="both", expand=True)

    # Tk 只負責尺寸;位置用絕對座標校正(見 _move)
    dim.update_idletasks()
    _move(dim, vs_left, vs_top)
    _move(chrome, vs_left, vs_top)

    # ---- 繪製
    def draw_idle() -> None:
        dcanvas.delete("all")              # 純遮罩(無洞)
        ccanvas.delete("all")
        cx, cy = vs_w // 2, vs_h // 2
        ccanvas.create_text(cx, cy - 20, text=t("sel_hint_main"),
                            fill="#ffffff", font=ui_font(17, True))
        ccanvas.create_text(cx, cy + 24, text=t("sel_hint_sub"),
                            fill="#d0d0d0", font=ui_font(12))

    def _rect(cur: tuple[int, int]):
        x0, y0 = state["start"]
        l, r = sorted((x0, cur[0]))
        top, bottom = sorted((y0, cur[1]))
        return l, top, r, bottom

    def _pt(e) -> tuple[int, int]:
        """事件 -> 虛擬桌面座標,並夾在螢幕範圍內。

        以事件的螢幕座標為準(視窗偏移、拖出邊界都不影響),
        夾在螢幕內:拖到最上緣時座標就是 0,可完整錄到第 0 列。
        指標最多只能到最後一個像素,距邊緣 1 像素時直接貼齊,
        才能錄滿整個螢幕。
        """
        x, y = getattr(e, "x_root", None), getattr(e, "y_root", None)
        if x is None or y is None:
            x, y = _cursor_pos() or (0, 0)
        x = min(max(x - vs_left, 0), vs_w)
        y = min(max(y - vs_top, 0), vs_h)
        if x >= vs_w - 1:
            x = vs_w
        if y >= vs_h - 1:
            y = vs_h
        return x, y

    def draw_drag(cur: tuple[int, int]) -> None:
        l, top, r, bottom = _rect(cur)
        # 遮罩層:選取區挖洞 -> 完全顯示原畫面
        dcanvas.delete("all")
        dcanvas.create_rectangle(l, top, r, bottom, fill=MASK, outline="")
        # chrome 層:銳利的框線、十字線、尺寸
        ccanvas.delete("all")
        ccanvas.create_rectangle(l, top, r, bottom, outline=ACCENT, width=3)
        ccanvas.create_line(0, top, vs_w, top, fill=ACCENT, dash=(6, 6))
        ccanvas.create_line(l, 0, l, vs_h, fill=ACCENT, dash=(6, 6))
        w, h = r - l, bottom - top
        ty = top - 14 if top > 34 else bottom + 22
        ccanvas.create_text(max(44, l), ty, text=f"{w} x {h}", fill=ACCENT,
                            font=("Consolas", 15, "bold"), anchor="w")

    # ---- 事件(兩層都綁,任一層收到都能操作)
    def on_press(e) -> None:
        state["start"] = _pt(e)
        draw_drag(state["start"])

    def on_drag(e) -> None:
        if state["start"] is not None:
            draw_drag(_pt(e))

    def on_release(e) -> None:
        if state["start"] is None:
            return
        l, top, r, bottom = _rect(_pt(e))
        w, h = r - l, bottom - top
        if w < MIN_SIZE or h < MIN_SIZE:
            state["start"] = None
            draw_idle()
            ccanvas.create_text(vs_w // 2, vs_h // 2 - 20,
                                text=t("sel_too_small"),
                                fill="#ffcc80",
                                font=ui_font(17, True))
            return
        # H.264 (yuv420p) 需要偶數寬高;貼齊螢幕邊緣時優先保留該邊
        if w % 2:
            if r == vs_w and l > 0:
                l += 1
            w -= 1
        if h % 2:
            if bottom == vs_h and top > 0:
                top += 1
            h -= 1
        region = Region(vs_left + l, vs_top + top, w, h)
        _close()
        on_done(region)

    def on_key(e) -> None:
        if getattr(e, "keysym", "") == "Escape":
            _close()
            if on_cancel:
                on_cancel()

    def _close() -> None:
        for w in (dim, chrome):
            try:
                w.grab_release()
            except Exception:
                pass
            try:
                w.destroy()
            except Exception:
                pass

    for cv in (dcanvas, ccanvas):
        cv.bind("<ButtonPress-1>", on_press)
        cv.bind("<B1-Motion>", on_drag)
        cv.bind("<ButtonRelease-1>", on_release)
    dim.bind("<KeyPress>", on_key)
    chrome.bind("<KeyPress>", on_key)

    draw_idle()
    chrome.lift()          # chrome 必須蓋在 dim 之上
    dim.lift()
    chrome.lift()
    dim.focus_force()
    dim.grab_set()         # 攔截輸入直到完成或取消
    dim.protocol("WM_DELETE_WINDOW", lambda: (_close(), on_cancel and on_cancel()))


# ---------------------------------------------------------------- 範圍提示框

class RegionOutline:
    """錄影範圍的綠色虛線框:顯示在錄影區外側,滑鼠完全穿透。"""

    def __init__(self, parent, margin: int = 8, inset: int = 3):
        self._parent = parent
        self._margin = margin    # 視窗比錄影區外擴的像素
        self._inset = inset      # 虛線距視窗邊界(即錄影區外側 margin-inset 像素)
        self._win = None

    @property
    def visible(self) -> bool:
        return self._win is not None

    def show(self, region: Region) -> None:
        import tkinter as tk
        self.hide()
        m = self._margin
        i = self._inset
        vl, vt, vw, vh = virtual_screen()
        vr, vb = vl + vw, vt + vh

        # 視窗外框:盡量框在錄影區外側,但一定留在螢幕內(負座標不可靠)
        wl = max(region.left - m, vl)
        wt = max(region.top - m, vt)
        wr = min(region.right + m, vr)
        wb = min(region.bottom + m, vb)
        w, h = wr - wl, wb - wt

        win = tk.Toplevel(self._parent)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.attributes("-transparentcolor", MASK)  # 底皆穿透,只留虛線
        win.geometry(f"{w}x{h}")
        canvas = tk.Canvas(win, bg=MASK, highlightthickness=0)
        canvas.pack(fill="both", expand=True)
        win.update_idletasks()
        _move(win, wl, wt)
        _set_click_through(win)   # 滑鼠完全穿透,不影響任何操作
        excluded = exclude_from_capture(win)

        # 虛線畫在錄影區外側 i 像素;貼齊螢幕邊緣時夾在螢幕內才看得到。
        # 若系統不支援「排除錄影」,就不往內縮,確保虛線不會被錄進畫面。
        if excluded:
            x0, y0 = max(region.left - i, vl + 1), max(region.top - i, vt + 1)
            x1 = min(region.right + i, vr - 1)
            y1 = min(region.bottom + i, vb - 1)
        else:
            x0, y0 = region.left - i, region.top - i
            x1, y1 = region.right + i, region.bottom + i
        canvas.create_rectangle(x0 - wl, y0 - wt, x1 - wl, y1 - wt,
                                outline=ACCENT, width=2, dash=(7, 5))
        self._win = win

    def hide(self) -> None:
        win, self._win = self._win, None
        if win is not None:
            try:
                win.destroy()
            except Exception:
                pass

    def destroy(self) -> None:
        self.hide()
