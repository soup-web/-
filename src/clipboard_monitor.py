"""
剪贴板监听服务 — 实时监控系统剪贴板变化。

职责：
- 通过定时轮询检测剪贴板内容变化
- 识别文字和图片类型
- 去重后将新内容写入 DataManager
"""

from PySide6.QtCore import QTimer
from PySide6.QtGui import QClipboard
from PySide6.QtWidgets import QApplication


class ClipboardMonitor:
    """
    剪贴板监听器。

    使用定时轮询检测剪贴板变化（PySide6 的 dataChanged 信号在不同平台
    行为不一致，轮询方式更可靠）。包含 1 秒防抖窗口。
    """

    def __init__(self, data_manager):
        """
        初始化监听器。

        Args:
            data_manager: DataManager 实例，用于存储记录
        """
        self._data_manager = data_manager
        self._last_hash: str | None = None  # 上次记录的内容哈希
        self._timer: QTimer | None = None
        self._debounce_count: int = 0
        self._debounce_target: int = 2  # 需要连续 2 次确认内容稳定才记录

    def start(self):
        """开始监听剪贴板。每 500ms 检查一次。"""
        if self._timer is not None:
            return  # 已经在运行

        # 记录当前剪贴板内容的哈希，避免启动时重复记录
        self._last_hash = self._get_current_hash()

        self._timer = QTimer()
        self._timer.timeout.connect(self._check_clipboard)
        self._timer.start(500)  # 每 500ms 轮询一次

    def stop(self):
        """停止监听剪贴板。"""
        if self._timer is not None:
            self._timer.stop()
            self._timer = None

    def _check_clipboard(self):
        """检查剪贴板内容是否发生变化。"""
        app = QApplication.instance()
        if app is None:
            return

        clipboard = app.clipboard()
        current_hash = self._get_current_hash()

        if current_hash is None:
            return  # 剪贴板为空，忽略

        if current_hash == self._last_hash:
            self._debounce_count = 0  # 重置防抖计数
            return

        # 内容变化了，但需要防抖确认内容已稳定
        self._last_hash = current_hash
        self._debounce_count += 1

        if self._debounce_count < self._debounce_target:
            return  # 还没达到防抖目标，继续等待

        # 内容已稳定，进行记录
        self._debounce_count = 0
        self._record_current()

    def _record_current(self):
        """将当前剪贴板内容写入数据库。"""
        app = QApplication.instance()
        if app is None:
            return

        clipboard = app.clipboard()
        mime_data = clipboard.mimeData()

        if mime_data.hasImage():
            # 图片内容
            pixmap = clipboard.pixmap()
            if pixmap and not pixmap.isNull():
                from utils.image_utils import pixmap_to_bytes
                image_bytes = pixmap_to_bytes(pixmap)
                self._data_manager.add_image_record(image_bytes)

        elif mime_data.hasText():
            # 文字内容
            text = mime_data.text()
            if text and text.strip():
                self._data_manager.add_text_record(text.strip())

    def _get_current_hash(self) -> str | None:
        """
        获取当前剪贴板内容的哈希值。
        返回 None 表示剪贴板为空或无法识别。
        """
        app = QApplication.instance()
        if app is None:
            return None

        clipboard = app.clipboard()
        mime_data = clipboard.mimeData()

        if mime_data.hasImage():
            pixmap = clipboard.pixmap()
            if pixmap and not pixmap.isNull():
                from utils.image_utils import compute_pixmap_hash
                return compute_pixmap_hash(pixmap)
        elif mime_data.hasText():
            text = mime_data.text()
            if text:
                import hashlib
                return hashlib.sha256(text.encode("utf-8")).hexdigest()

        return None
