"""
搜索栏组件 — 顶部搜索输入框。

功能：
- 实时输入搜索（300ms 延迟）
- 清除按钮（右侧 X）
- 占位文字提示
"""

from PySide6.QtWidgets import QLineEdit, QHBoxLayout, QWidget, QPushButton
from PySide6.QtCore import QTimer, Qt


class SearchBar(QLineEdit):
    """搜索输入框 — 实时过滤剪贴板记录。"""

    def __init__(self, on_search_changed):
        """
        Args:
            on_search_changed: 搜索文本变化回调，接收 str 参数
        """
        super().__init__()
        self._on_search_changed = on_search_changed

        # 防抖定时器：用户停止输入 300ms 后才触发搜索
        self._debounce_timer = QTimer()
        self._debounce_timer.setSingleShot(True)
        self._debounce_timer.setInterval(300)
        self._debounce_timer.timeout.connect(self._emit_search)

        self._setup_ui()

    def _setup_ui(self):
        """初始化搜索框外观。"""
        self.setObjectName("SearchBar")
        self.setPlaceholderText("搜索剪贴板历史...")
        self.setClearButtonEnabled(True)  # Qt 内置清除按钮

        # 监听文本变化
        self.textChanged.connect(self._on_text_changed)

    def _on_text_changed(self):
        """文本变化时启动防抖定时器。"""
        self._debounce_timer.start()

    def _emit_search(self):
        """防抖结束，触发搜索回调。"""
        self._on_search_changed(self.text())
