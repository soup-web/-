"""
开机自启管理 — 通过 Windows 注册表控制应用随系统启动。

注册表路径：
HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run
"""

import os
import sys
import winreg


class AutoStartManager:
    """Windows 开机自启管理器。"""

    APP_NAME = "ClipboardHistory"
    _REG_KEY = R"Software\Microsoft\Windows\CurrentVersion\Run"

    @classmethod
    def is_enabled(cls) -> bool:
        """检查当前是否已启用开机自启。"""
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, cls._REG_KEY, 0, winreg.KEY_READ
            ) as key:
                try:
                    value, _ = winreg.QueryValueEx(key, cls.APP_NAME)
                    return bool(value)
                except FileNotFoundError:
                    return False
        except OSError:
            return False

    @classmethod
    def enable(cls, exe_path: str | None = None):
        """
        启用开机自启。

        Args:
            exe_path: 要启动的程序路径。为 None 时自动检测。
        """
        if exe_path is None:
            exe_path = cls._get_app_path()

        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, cls._REG_KEY, 0, winreg.KEY_SET_VALUE
            ) as key:
                winreg.SetValueEx(key, cls.APP_NAME, 0, winreg.REG_SZ, exe_path)
        except OSError:
            pass  # 无权限时静默失败

    @classmethod
    def disable(cls):
        """禁用开机自启。"""
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, cls._REG_KEY, 0,
                winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE,
            ) as key:
                try:
                    winreg.DeleteValue(key, cls.APP_NAME)
                except FileNotFoundError:
                    pass  # 本来就没注册，忽略
        except OSError:
            pass

    @classmethod
    def _get_app_path(cls) -> str:
        """
        获取当前应用的启动路径。

        - PyInstaller 打包后：指向 .exe 文件路径
        - 开发模式：指向 python.exe + main.py 的完整命令行
        """
        # 判断是否在 PyInstaller 打包环境中运行
        if getattr(sys, "frozen", False):
            # 打包后的环境
            return sys.executable

        # 开发环境：构造 "pythonw.exe X:\path\to\main.py" 命令
        # 使用 pythonw.exe 避免开机时弹出命令行窗口
        main_script = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "main.py")
        )
        pythonw_path = os.path.join(
            os.path.dirname(sys.executable), "pythonw.exe"
        )
        # 如果 pythonw.exe 不存在，回退到 python.exe
        if not os.path.exists(pythonw_path):
            pythonw_path = sys.executable
        return f'"{pythonw_path}" "{main_script}"'
