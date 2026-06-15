"""
系统托盘 — 任务栏右下角图标管理。

功能：
- 程序化绘制淡蓝色剪贴板图标
- 左键单击：显示/隐藏主窗口
- 右键菜单：显示主窗口 / 退出程序
"""

from PySide6.QtWidgets import QSystemTrayIcon, QMenu
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QPen, QBrush, QFont
from PySide6.QtCore import Qt


def _create_tray_icon() -> QIcon:
    """
    程序化绘制一个剪贴板托盘图标（32x32）。

    图标描述：淡蓝色圆角矩形剪贴板，带几行横线表示文字内容。
    """
    size = 32
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # 剪贴板主体（圆角矩形）
    board_rect = pixmap.rect().adjusted(4, 3, -4, -3)
    painter.setBrush(QColor("#B3D9FF"))
    painter.setPen(QPen(QColor("#87CEEB"), 1.5))
    painter.drawRoundedRect(board_rect, 5, 5)

    # 顶部夹子
    clip_x, clip_y = 11, 3
    clip_w, clip_h = 10, 5
    painter.setBrush(QColor("#87CEEB"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(clip_x, clip_y, clip_w, clip_h, 2, 2)

    # 文字横线（模拟文本行）
    painter.setPen(QPen(QColor("#FFFFFF"), 2))
    line_y_start = 14
    for i in range(3):
        y = line_y_start + i * 6
        painter.drawLine(9, y, 23, y)

    painter.end()
    return QIcon(pixmap)


class SystemTray(QSystemTrayIcon):
    """系统托盘图标管理。"""

    def __init__(self, main_window, app_controller):
        """
        Args:
            main_window: MainWindow 实例
            app_controller: AppController 实例（用于退出）
        """
        super().__init__()
        self._main_window = main_window
        self._app_controller = app_controller
        self._setup_tray()

    def _setup_tray(self):
        """初始化托盘图标和右键菜单。"""
        # 设置图标
        icon = _create_tray_icon()
        self.setIcon(icon)
        self.setToolTip("剪贴板历史 — Ctrl+Shift+V 打开")

        # 右键菜单
        menu = QMenu()

        show_action = menu.addAction("显示主窗口")
        show_action.triggered.connect(self._show_main_window)

        menu.addSeparator()

        quit_action = menu.addAction("退出")
        quit_action.triggered.connect(self._app_controller.quit)

        self.setContextMenu(menu)

        # 左键点击 → 显示/隐藏窗口
        self.activated.connect(self._on_activated)

    def _on_activated(self, reason):
        """托盘图标被点击。"""
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            # 左键单击
            self._show_main_window()

    def _show_main_window(self):
        """显示并激活主窗口。"""
        self._main_window.show_and_focus()
