"""
设置窗口 — 存储期限、开机自启等配置。

选项：
- 存储期限下拉选择
- 开机自动启动开关
- 快捷键展示
- 关于信息
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QComboBox, QCheckBox, QFormLayout, QFrame,
)
from PySide6.QtCore import Qt

from .styles import (
    WINDOW_RADIUS, TEXT_PRIMARY, TEXT_SECONDARY,
    PRIMARY_DARK, PRIMARY_LIGHT, DIVIDER, BG_WHITE,
)


class SettingsWindow(QWidget):
    """设置窗口。"""

    STORAGE_OPTIONS = ["1", "3", "5", "7", "30"]  # 天数选项

    def __init__(self, data_manager, on_settings_changed=None):
        """
        Args:
            data_manager: DataManager 实例
            on_settings_changed: 设置保存后的回调
        """
        super().__init__()
        self.data_manager = data_manager
        self._on_settings_changed = on_settings_changed
        self._setup_window()
        self._setup_ui()
        self._load_settings()

    def _setup_window(self):
        """设置窗口属性。"""
        self.setWindowTitle("设置")
        self.setFixedSize(360, 300)
        self.setObjectName("SettingsWindow")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )

    def _setup_ui(self):
        """构建设置界面。"""
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(16)

        # --- 标题栏 ---
        title_layout = QHBoxLayout()
        title = QLabel("设置")
        title.setStyleSheet(
            f"font-size: 16px; font-weight: bold; color: {PRIMARY_DARK};"
        )
        title_layout.addWidget(title)
        title_layout.addStretch()

        # 关闭按钮
        close_btn = QLabel("✕")
        close_btn.setStyleSheet(
            f"font-size: 16px; color: {TEXT_SECONDARY}; padding: 4px 8px;"
        )
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.mousePressEvent = lambda e: self.hide()
        title_layout.addWidget(close_btn)

        root.addLayout(title_layout)

        # --- 分隔线 ---
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet(f"color: {DIVIDER};")
        root.addWidget(line)

        # --- 表单 ---
        form = QFormLayout()
        form.setSpacing(14)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        # 存储期限
        self.storage_combo = QComboBox()
        for option in self.STORAGE_OPTIONS:
            self.storage_combo.addItem(f"{option} 天", option)
        self.storage_combo.setCurrentIndex(1)  # 默认 3 天
        self.storage_combo.currentIndexChanged.connect(self._on_storage_changed)

        storage_label = QLabel("存储期限")
        storage_label.setStyleSheet(f"font-size: 13px; color: {TEXT_PRIMARY};")
        form.addRow(storage_label, self.storage_combo)

        # 开机自启
        self.auto_start_checkbox = QCheckBox()
        self.auto_start_checkbox.stateChanged.connect(self._on_auto_start_changed)

        auto_label = QLabel("开机自动启动")
        auto_label.setStyleSheet(f"font-size: 13px; color: {TEXT_PRIMARY};")
        form.addRow(auto_label, self.auto_start_checkbox)

        root.addLayout(form)

        root.addStretch()

        # --- 快捷键信息 ---
        hotkey_label = QLabel("全局快捷键：Ctrl + Shift + V")
        hotkey_label.setStyleSheet(f"font-size: 12px; color: {TEXT_SECONDARY};")
        hotkey_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(hotkey_label)

        # --- 关于信息 ---
        about = QLabel("剪贴板历史 v1.0")
        about.setObjectName("AboutLabel")
        about.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(about)

    def _load_settings(self):
        """从数据库加载当前设置值。"""
        days = self.data_manager.get_setting("storage_days", "3")
        for i in range(self.storage_combo.count()):
            if self.storage_combo.itemData(i) == days:
                self.storage_combo.setCurrentIndex(i)
                break

        auto_start = self.data_manager.get_setting("auto_start", "0")
        self.auto_start_checkbox.setChecked(auto_start == "1")

    def _on_storage_changed(self):
        """存储期限变更时保存。"""
        days = self.storage_combo.currentData()
        self.data_manager.set_setting("storage_days", days)
        if self._on_settings_changed:
            self._on_settings_changed()

    def _on_auto_start_changed(self):
        """开机自启变更时保存。"""
        enabled = "1" if self.auto_start_checkbox.isChecked() else "0"
        self.data_manager.set_setting("auto_start", enabled)

        # 实际写入/删除注册表
        from utils.auto_start import AutoStartManager
        if enabled == "1":
            import sys
            AutoStartManager.enable(sys.executable)
        else:
            AutoStartManager.disable()

    def closeEvent(self, event):
        """关闭时隐藏窗口（不退出）。"""
        event.ignore()
        self.hide()
