"""
设置窗口 — 存储期限、快捷键、开机自启等配置。

选项：
- 存储期限下拉选择
- 全局快捷键下拉选择
- 开机自动启动开关
- 关于信息
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QComboBox, QCheckBox, QFormLayout, QFrame, QMessageBox,
)
from PySide6.QtCore import Qt

from .styles import (
    TEXT_PRIMARY, TEXT_SECONDARY,
    PRIMARY_DARK, DIVIDER,
)


class SettingsWindow(QWidget):
    """设置窗口。"""

    STORAGE_OPTIONS = ["1", "3", "5", "7", "30"]  # 天数选项

    def __init__(self, data_manager, on_settings_changed=None,
                 on_hotkey_changed=None):
        """
        Args:
            data_manager: DataManager 实例
            on_settings_changed: 设置保存后的回调
            on_hotkey_changed: 快捷键变更回调(hotkey_str) -> bool
        """
        super().__init__()
        self.data_manager = data_manager
        self._on_settings_changed = on_settings_changed
        self._on_hotkey_changed = on_hotkey_changed
        self._hotkey_changing = False  # 防止加载时触发保存
        self._setup_window()
        self._setup_ui()
        self._load_settings()

    def _setup_window(self):
        """设置窗口属性。"""
        self.setWindowTitle("设置")
        self.setFixedSize(360, 360)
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

        # 全局快捷键
        self.hotkey_combo = QComboBox()
        from utils.hotkey import HotkeyManager
        for hk in HotkeyManager.ALL_PRESETS:
            self.hotkey_combo.addItem(hk, hk)
        self.hotkey_combo.currentIndexChanged.connect(self._on_hotkey_selected)

        hotkey_label = QLabel("全局快捷键")
        hotkey_label.setStyleSheet(f"font-size: 13px; color: {TEXT_PRIMARY};")
        form.addRow(hotkey_label, self.hotkey_combo)

        # 开机自启
        self.auto_start_checkbox = QCheckBox()
        self.auto_start_checkbox.stateChanged.connect(self._on_auto_start_changed)

        auto_label = QLabel("开机自动启动")
        auto_label.setStyleSheet(f"font-size: 13px; color: {TEXT_PRIMARY};")
        form.addRow(auto_label, self.auto_start_checkbox)

        root.addLayout(form)

        root.addStretch()

        # --- 关于信息 ---
        about = QLabel("剪贴板历史 v1.0")
        about.setObjectName("AboutLabel")
        about.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(about)

    def _load_settings(self):
        """从数据库加载当前设置值。"""
        self._hotkey_changing = True

        # 存储期限
        days = self.data_manager.get_setting("storage_days", "3")
        for i in range(self.storage_combo.count()):
            if self.storage_combo.itemData(i) == days:
                self.storage_combo.setCurrentIndex(i)
                break

        # 快捷键
        hotkey = self.data_manager.get_setting("hotkey", "Ctrl+Shift+V")
        for i in range(self.hotkey_combo.count()):
            if self.hotkey_combo.itemData(i) == hotkey:
                self.hotkey_combo.setCurrentIndex(i)
                break

        # 开机自启
        auto_start = self.data_manager.get_setting("auto_start", "0")
        self.auto_start_checkbox.setChecked(auto_start == "1")

        self._hotkey_changing = False

    def _on_storage_changed(self):
        """存储期限变更时保存。"""
        days = self.storage_combo.currentData()
        self.data_manager.set_setting("storage_days", days)
        if self._on_settings_changed:
            self._on_settings_changed()

    def _on_hotkey_selected(self, index):
        """快捷键变更时尝试注册并保存。"""
        if self._hotkey_changing:
            return  # 初始化加载阶段，不触发变更

        hotkey_str = self.hotkey_combo.itemData(index)
        if hotkey_str is None:
            return

        # 尝试注册新快捷键
        ok = False
        if self._on_hotkey_changed:
            ok = self._on_hotkey_changed(hotkey_str)

        if ok:
            self.data_manager.set_setting("hotkey", hotkey_str)
        else:
            # 注册失败，回滚下拉框到原来的值
            QMessageBox.warning(
                self,
                "快捷键冲突",
                f"{hotkey_str} 已被其他程序占用，请尝试其他组合。",
            )
            # 回滚到当前已注册的快捷键
            current = self.data_manager.get_setting("hotkey", "Ctrl+Shift+V")
            self._hotkey_changing = True
            for i in range(self.hotkey_combo.count()):
                if self.hotkey_combo.itemData(i) == current:
                    self.hotkey_combo.setCurrentIndex(i)
                    break
            self._hotkey_changing = False

    def _on_auto_start_changed(self):
        """开机自启变更时保存。"""
        enabled = "1" if self.auto_start_checkbox.isChecked() else "0"
        self.data_manager.set_setting("auto_start", enabled)

        # 实际写入/删除注册表
        from utils.auto_start import AutoStartManager
        if enabled == "1":
            AutoStartManager.enable()  # 不传参数，让 _get_app_path() 构造完整命令行
        else:
            AutoStartManager.disable()

    def closeEvent(self, event):
        """关闭时隐藏窗口（不退出）。"""
        event.ignore()
        self.hide()
