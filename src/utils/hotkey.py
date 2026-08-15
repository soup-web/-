"""
全局热键管理 — 通过 Windows API 注册系统级快捷键。

使用 RegisterHotKey / UnregisterHotKey 实现，支持动态切换快捷键。

支持的修饰键：Ctrl、Shift、Alt、Win
支持的字母/数字键：A-Z、0-9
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

# 虚拟键码映射（字母 A-Z = 0x41-0x5A，数字 0-9 = 0x30-0x39）
_VK_MAP = {}
for i in range(26):
    _VK_MAP[chr(ord('A') + i)] = 0x41 + i
for i in range(10):
    _VK_MAP[str(i)] = 0x30 + i

# 修饰键名称映射
_MOD_NAME_MAP = {
    MOD_CONTROL: "Ctrl",
    MOD_SHIFT: "Shift",
    MOD_ALT: "Alt",
    MOD_WIN: "Win",
}

# 注册/注销热键的 Win32 API
_RegisterHotKey = ctypes.windll.user32.RegisterHotKey
_RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
_RegisterHotKey.restype = wintypes.BOOL

_UnregisterHotKey = ctypes.windll.user32.UnregisterHotKey
_UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
_UnregisterHotKey.restype = wintypes.BOOL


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


# 候选快捷键列表（按推荐优先级排列，避免常见冲突）
FALLBACK_HOTKEYS = [
    "Ctrl+Alt+V",
    "Win+Shift+V",
    "Alt+Shift+V",
    "Ctrl+Alt+Shift+V",
    "Ctrl+Shift+V",   # 原始默认值，放在最后尝试
]


class HotkeyManager(QAbstractNativeEventFilter):
    """
    全局热键管理器。

    使用 Windows RegisterHotKey API 注册一个全局热键，
    通过 QAbstractNativeEventFilter 监听 WM_HOTKEY 消息。
    支持注销旧热键并注册新的热键组合。
    """

    HOTKEY_ID = 1  # 热键标识符

    # 所有可选的快捷键组合
    ALL_PRESETS = FALLBACK_HOTKEYS

    def __init__(self, callback):
        """
        Args:
            callback: 热键触发时的回调函数（无参数）
        """
        super().__init__()
        self.callback = callback
        self._registered = False
        self._current_hotkey: str = ""

    # ================================================================
    #  快捷键编码/解码
    # ================================================================

    @staticmethod
    def parse(hotkey_str: str) -> tuple[int, int] | None:
        """
        将快捷键字符串解析为 (修饰键位掩码, 虚拟键码)。

        Args:
            hotkey_str: 如 "Ctrl+Shift+V" 或 "Ctrl+Alt+V"

        Returns:
            (modifiers, vk_code) 元组，或解析失败时返回 None
        """
        parts = hotkey_str.strip().split("+")
        if len(parts) < 2:
            return None

        # 最后一部分是主键
        main_key = parts[-1].upper().strip()
        vk = _VK_MAP.get(main_key)
        if vk is None:
            return None

        # 前面的部分是修饰键
        modifiers = 0
        for mod_name in parts[:-1]:
            mod_name = mod_name.strip().lower()
            if mod_name == "ctrl":
                modifiers |= MOD_CONTROL
            elif mod_name == "shift":
                modifiers |= MOD_SHIFT
            elif mod_name == "alt":
                modifiers |= MOD_ALT
            elif mod_name == "win":
                modifiers |= MOD_WIN
            else:
                return None

        return (modifiers, vk)

    @staticmethod
    def to_string(modifiers: int, vk: int) -> str:
        """
        将 (修饰键位掩码, 虚拟键码) 转换为人类可读字符串。
        """
        parts = []
        if modifiers & MOD_CONTROL:
            parts.append("Ctrl")
        if modifiers & MOD_ALT:
            parts.append("Alt")
        if modifiers & MOD_SHIFT:
            parts.append("Shift")
        if modifiers & MOD_WIN:
            parts.append("Win")

        # 反转虚拟键码映射找到对应字符
        main_key = None
        for ch, code in _VK_MAP.items():
            if code == vk:
                main_key = ch
                break
        if main_key is None:
            main_key = f"0x{vk:02X}"

        parts.append(main_key)
        return "+".join(parts)

    # ================================================================
    #  注册/注销
    # ================================================================

    def register(self, hotkey_str: str = "") -> bool:
        """
        注册全局热键。

        Args:
            hotkey_str: 快捷键字符串（如 "Ctrl+Shift+V"）。
                        为空时使用最后一个成功注册的热键。

        Returns:
            True 表示注册成功
        """
        if not hotkey_str:
            hotkey_str = self._current_hotkey or FALLBACK_HOTKEYS[0]

        # 如果已注册同一个热键，直接返回
        if self._registered and hotkey_str == self._current_hotkey:
            return True

        # 先注销旧热键
        if self._registered:
            self._unregister_internal()

        parsed = self.parse(hotkey_str)
        if parsed is None:
            return False

        modifiers, vk = parsed
        result = _RegisterHotKey(None, self.HOTKEY_ID, modifiers, vk)

        if result:
            self._registered = True
            self._current_hotkey = hotkey_str

        return bool(result)

    def unregister(self) -> bool:
        """
        注销当前的全局热键。

        Returns:
            True 表示注销成功
        """
        if not self._registered:
            return True
        return self._unregister_internal()

    def _unregister_internal(self) -> bool:
        """内部注销热键（不检查 _registered）。"""
        result = _UnregisterHotKey(None, self.HOTKEY_ID)
        self._registered = False
        self._current_hotkey = ""
        return bool(result)

    @property
    def current_hotkey(self) -> str:
        """当前已注册的快捷键字符串，未注册时为空。"""
        return self._current_hotkey

    @property
    def is_registered(self) -> bool:
        """是否已注册热键。"""
        return self._registered

    # ================================================================
    #  自动尝试注册（按优先级回退）
    # ================================================================

    def auto_register(self, preferred: str = "") -> str:
        """
        尝试注册快捷键，按优先级回退。

        先尝试 preferred 指定的快捷键，失败后依次尝试 FALLBACK_HOTKEYS。

        Args:
            preferred: 用户首选快捷键，为空时从 FALLBACK_HOTKEYS[0] 开始

        Returns:
            成功注册的快捷键字符串，全部失败时返回空字符串
        """
        candidates = []
        if preferred:
            candidates.append(preferred)
            for hk in FALLBACK_HOTKEYS:
                if hk != preferred:
                    candidates.append(hk)
        else:
            candidates = list(FALLBACK_HOTKEYS)

        for hotkey_str in candidates:
            if self.register(hotkey_str):
                return hotkey_str

        return ""

    # ================================================================
    #  Qt 原生事件过滤
    # ================================================================

    def nativeEventFilter(self, event_type, message):
        """
        捕获 Windows 原生事件，检测 WM_HOTKEY。
        """
        msg = ctypes.cast(
            ctypes.c_void_p(int(message)),
            ctypes.POINTER(MSG),
        )

        if msg.contents.message == WM_HOTKEY and msg.contents.wParam == self.HOTKEY_ID:
            self.callback()
            return True, 0

        return False, 0
