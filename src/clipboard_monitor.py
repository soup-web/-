"""
剪贴板监听服务 — 实时监控系统剪贴板变化。

职责：
- 通过 dataChanged 信号即时感知剪贴板变化
- 通过定时轮询兜底检测信号未覆盖到的变化
- 识别文字和图片类型
- 去重后将新内容写入 DataManager
- 新增记录时发出 record_added 信号，供界面即时刷新
"""

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtWidgets import QApplication


class ClipboardMonitor(QObject):
    """
    剪贴板监听器。

    优先使用 QClipboard.dataChanged 信号即时感知剪贴板变化，
    同时保留定时轮询作为兜底（部分场景下信号可能不触发）。
    内容去重由 DataManager 的哈希去重完成，因此无需额外的防抖窗口。
    """

    # 新增记录时发出，参数为完整记录字典，供外部（如主窗口）即时刷新列表
    record_added = Signal(dict)

    # 轮询兜底间隔（毫秒）
    POLL_INTERVAL_MS = 500

    def __init__(self, data_manager):
        """
        初始化监听器。

        Args:
            data_manager: DataManager 实例，用于存储记录
        """
        super().__init__()
        self._data_manager = data_manager
        self._last_hash: str | None = None  # 上次记录的内容哈希
        self._timer: QTimer | None = None

    def start(self):
        """开始监听剪贴板。"""
        if self._timer is not None:
            return  # 已经在运行

        clipboard = QApplication.instance().clipboard()

        # 记录当前剪贴板内容的哈希，避免启动时重复记录
        self._last_hash = self._get_current_hash()

        # 信号通道：剪贴板变化即时通知
        clipboard.dataChanged.connect(self._check_clipboard)

        # 轮询通道：兜底检测信号未覆盖到的变化
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._check_clipboard)
        self._timer.start(self.POLL_INTERVAL_MS)

    def stop(self):
        """停止监听剪贴板。"""
        if self._timer is not None:
            self._timer.stop()
            self._timer = None

        app = QApplication.instance()
        if app is not None:
            try:
                app.clipboard().dataChanged.disconnect(self._check_clipboard)
            except (TypeError, RuntimeError):
                pass  # 尚未连接或已断开，忽略

    def sync_baseline(self):
        """
        应用自身写入剪贴板后调用。

        将当前剪贴板内容设为基线，避免后续 dataChanged / 轮询把"回填"
        误判为新复制而触发记录或重排。
        """
        self._last_hash = self._get_current_hash()

    def _check_clipboard(self):
        """检测剪贴板内容是否发生变化，发生变化则记录。"""
        current_hash = self._get_current_hash()

        if current_hash is None or current_hash == self._last_hash:
            return  # 剪贴板为空或未变化，忽略

        self._last_hash = current_hash
        self._record_current()

    def _record_current(self):
        """将当前剪贴板内容写入数据库，成功新增则发出信号。"""
        app = QApplication.instance()
        if app is None:
            return

        clipboard = app.clipboard()
        mime_data = clipboard.mimeData()
        if mime_data is None:
            return  # 剪贴板数据不可用，忽略

        record = None

        if mime_data.hasImage():
            # 图片内容
            pixmap = clipboard.pixmap()
            if pixmap and not pixmap.isNull():
                from utils.image_utils import pixmap_to_bytes
                image_bytes = pixmap_to_bytes(pixmap)
                record = self._data_manager.add_image_record(image_bytes)

        elif mime_data.hasText():
            # 文字内容
            text = mime_data.text()
            if text and text.strip():
                record = self._data_manager.add_text_record(text.strip())

        if record:
            self.record_added.emit(record)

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

        if mime_data is None:
            return None  # 剪贴板数据不可用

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
