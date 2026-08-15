"""
应用主控制器 — 协调各模块的生命周期。

职责：
- 初始化 QApplication
- 创建各模块实例并建立连接
- 管理应用启动和退出
"""

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon
from PySide6.QtCore import Qt


class AppController:
    """
    应用主控制器。

    负责创建和管理所有模块，协调它们之间的通信。
    """

    def __init__(self):
        """初始化 QApplication 和所有功能模块。"""
        # Qt 应用（必须最先创建）
        self.qapp = QApplication([])
        self.qapp.setQuitOnLastWindowClosed(False)  # 关闭窗口不退出
        self.qapp.setApplicationName("ClipboardHistory")

        # 数据层
        from data_manager import DataManager
        self.data_manager = DataManager()

        # 初始清理过期记录
        self._run_initial_cleanup()

        # UI 层
        from ui.main_window import MainWindow
        self.main_window = MainWindow(self.data_manager, app_controller=self)

        # 系统托盘
        from ui.system_tray import SystemTray
        self.tray = SystemTray(self.main_window, self)
        self.tray.show()

        # 全局热键（优先使用用户保存的快捷键，失败时自动回退）
        from utils.hotkey import HotkeyManager
        self.hotkey = HotkeyManager(callback=self._on_hotkey)
        preferred = self.data_manager.get_setting("hotkey", "Ctrl+Shift+V")
        actual_hotkey = self.hotkey.auto_register(preferred)
        if actual_hotkey:
            # 如果回退到了不同的快捷键，更新设置
            if actual_hotkey != preferred:
                self.data_manager.set_setting("hotkey", actual_hotkey)
        else:
            # 所有快捷键都注册失败，延迟提示用户
            from PySide6.QtCore import QTimer
            QTimer.singleShot(500, lambda: self._warn_hotkey_failed())

        # 将事件过滤器安装到应用上
        self.qapp.installNativeEventFilter(self.hotkey)

        # 剪贴板监听
        from clipboard_monitor import ClipboardMonitor
        self.monitor = ClipboardMonitor(self.data_manager)
        self.monitor.start()

        # 监听器新增记录时，即时刷新主窗口列表
        self.monitor.record_added.connect(self._on_new_record)

        # 定时刷新主窗口列表（兜底：处理过期清理、外部数据变化等）
        from PySide6.QtCore import QTimer
        self._refresh_timer = QTimer()
        self._refresh_timer.timeout.connect(self._on_periodic_refresh)
        self._refresh_timer.start(2000)  # 每 2 秒检查一次

        # 记录当前记录数，用于判断是否有新记录
        self._last_record_count = self.data_manager.get_record_count()

        # 启动时显示一次主窗口，让用户知道应用已启动
        self.main_window.show_and_focus()

    def run(self):
        """启动 Qt 事件主循环。"""
        self.qapp.exec()

    def quit(self):
        """安全退出应用：清理资源后退出。"""
        # 停止监听
        self.monitor.stop()

        # 注销热键
        self.hotkey.unregister()

        # 关闭数据库
        self.data_manager.close()

        # 隐藏托盘和窗口
        self.tray.hide()
        self.main_window.close()

        # 退出 Qt
        self.qapp.quit()

    # ================================================================
    #  内部方法
    # ================================================================

    def _on_hotkey(self):
        """全局热键触发 → 显示主窗口。"""
        self.main_window.show_and_focus()

    def _on_periodic_refresh(self):
        """定时检查是否有新记录，有则刷新列表（兜底）。"""
        current_count = self.data_manager.get_record_count()
        if current_count != self._last_record_count:
            self._last_record_count = current_count
            # 仅在窗口可见时刷新
            if self.main_window.isVisible():
                self.main_window.refresh_list()

    def _on_new_record(self, record: dict):
        """监听器新增记录后即时刷新窗口列表（窗口可见时）。"""
        if self.main_window.isVisible():
            self.main_window.on_record_added(record)
        # 同步记录数，避免兜底定时器重复刷新
        self._last_record_count = self.data_manager.get_record_count()

    def on_self_copy(self):
        """应用自身回填剪贴板后调用，同步监听器基线，避免触发记录/重排。"""
        self.monitor.sync_baseline()

    def _run_initial_cleanup(self):
        """应用启动时清理过期记录。"""
        days_str = self.data_manager.get_setting("storage_days", "3")
        try:
            days = int(days_str)
            self.data_manager.clean_expired(days)
        except ValueError:
            pass

    def change_hotkey(self, hotkey_str: str) -> bool:
        """
        更换全局快捷键。

        Args:
            hotkey_str: 快捷键字符串（如 "Ctrl+Alt+V"）

        Returns:
            True 表示切换成功
        """
        ok = self.hotkey.register(hotkey_str)
        if ok:
            self.data_manager.set_setting("hotkey", hotkey_str)
        return ok

    def _warn_hotkey_failed(self):
        """热键注册失败时提示用户（所有候选键都失败时调用）。"""
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.warning(
            self.main_window,
            "快捷键注册失败",
            "所有候选快捷键均注册失败，\n"
            "可能被微信、QQ 或其他程序全部占用。\n\n"
            "您仍可通过以下方式唤出窗口：\n"
            "  • 双击项目目录中的「启动剪贴板.vbs」\n"
            "  • 双击桌面上的启动器\n"
            "  • 点击系统托盘图标\n\n"
            "请先在「设置」中更换快捷键，\n"
            "或关闭占用快捷键的其他程序后重新启动。",
        )
