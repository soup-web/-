"""
全局热键管理 — 通过 Windows API 注册系统级快捷键。

使用 RegisterHotKey / UnregisterHotKey 实现，无需额外依赖。

热键：Ctrl+Shift+V (MOD_CONTROL | MOD_SHIFT | 0x56)
"""

import ctypes
from ctypes import wintypes
from PySide6.QtCore import QAbstractNativeEventFilter


# Windows API 常量
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008

WM_HOTKEY = 0x0312

# 注册/注销热键的 Win32 API
_RegisterHotKey = ctypes.windll.user32.RegisterHotKey
_RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
_RegisterHotKey.restype = wintypes.BOOL

_UnregisterHotKey = ctypes.windll.user32.UnregisterHotKey
_UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
_UnregisterHotKey.restype = wintypes.BOOL


class HotkeyManager(QAbstractNativeEventFilter):
    """
    全局热键管理器。

    通过 Windows RegisterHotKey API 注册 Ctrl+Shift+V，
    并使用 QAbstractNativeEventFilter 捕获 WM_HOTKEY 消息。
    """

    HOTKEY_ID = 1  # 热键标识符

    def __init__(self, callback):
        """
        Args:
            callback: 热键触发时的回调函数（无参数）
        """
        super().__init__()
        self.callback = callback
        self._registered = False

    def register(self) -> bool:
        """
        注册全局热键 Ctrl+Shift+V。

        Returns:
            True 表示注册成功
        """
        if self._registered:
            return True

        # Ctrl + Shift + V
        modifiers = MOD_CONTROL | MOD_SHIFT
        vk_v = 0x56  # 虚拟键码 'V'

        # 需要传入窗口句柄，这里用 None（NULL），
        # 消息会发送到当前线程的消息队列
        result = _RegisterHotKey(None, self.HOTKEY_ID, modifiers, vk_v)

        if result:
            self._registered = True

        return result

    def unregister(self) -> bool:
        """
        注销全局热键。

        Returns:
            True 表示注销成功
        """
        if not self._registered:
            return True

        result = _UnregisterHotKey(None, self.HOTKEY_ID)
        self._registered = False
        return result

    def nativeEventFilter(self, event_type, message):
        """
        捕获 Windows 原生事件，检测 WM_HOTKEY。

        这是 QAbstractNativeEventFilter 的回调方法，
        Qt 事件循环会在处理每个原生事件前调用此方法。
        """
        # MSG 结构体指针
        msg = ctypes.cast(
            ctypes.c_void_p(int(message)),
            ctypes.POINTER(MSG),
        )

        if msg.contents.message == WM_HOTKEY and msg.contents.wParam == self.HOTKEY_ID:
            self.callback()
            return True, 0  # 事件已处理

        return False, 0  # 继续传递事件


class MSG(ctypes.Structure):
    """Windows MSG 结构体（精简版，仅所需字段）。"""
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("message", wintypes.UINT),
        ("wParam", wintypes.WPARAM),
        ("lParam", wintypes.LPARAM),
        ("time", wintypes.DWORD),
        ("pt_x", ctypes.c_long),
        ("pt_y", ctypes.c_long),
    ]
