"""
卡片组件 — 单条剪贴板记录的展示卡片。

展示内容：
- 文字卡片：完整文字内容
- 图片卡片：缩略图预览
- 置顶/删除按钮
- 点击复制到剪贴板

相对时间的显示：刚刚 / X分钟前 / X小时前 / X天前
"""

from datetime import datetime

from PySide6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QPixmap

from .styles import IMAGE_THUMB_MAX_HEIGHT


class CardWidget(QFrame):
    """单条剪贴板记录卡片。"""

    def __init__(self, record: dict, on_copy, on_pin, on_delete):
        """
        Args:
            record: 数据库记录字典
            on_copy: 点击卡片复制回调
            on_pin: 点击置顶按钮回调
            on_delete: 点击删除按钮回调
        """
        super().__init__()
        self.record = record
        self._on_copy = on_copy
        self._on_pin = on_pin
        self._on_delete = on_delete

        self.setObjectName("CardWidget")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._setup_ui()

    def _setup_ui(self):
        """初始化卡片 UI。"""
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 10, 12, 10)
        root.setSpacing(6)

        # ----- 内容区域 -----
        if self.record["content_type"] == "image":
            self._add_image_content(root)
        else:
            self._add_text_content(root)

        # ----- 底部：时间 + 操作按钮 -----
        bottom = QHBoxLayout()
        bottom.setContentsMargins(0, 0, 0, 0)

        # 时间
        time_label = QLabel(self._format_time(self.record["created_at"]))
        time_label.setObjectName("CardTime")
        bottom.addWidget(time_label)

        bottom.addStretch()

        # 置顶按钮
        pin_text = "已置顶" if self.record["is_pinned"] else "置顶"
        pin_btn = QPushButton(pin_text)
        pin_btn.setObjectName("PinButton")
        pin_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        pin_btn.clicked.connect(lambda: self._on_pin(self.record))
        bottom.addWidget(pin_btn)

        # 删除按钮
        del_btn = QPushButton("删除")
        del_btn.setObjectName("DeleteButton")
        del_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        del_btn.clicked.connect(lambda: self._on_delete(self.record))
        bottom.addWidget(del_btn)

        root.addLayout(bottom)

    def _add_text_content(self, layout: QVBoxLayout):
        """添加文字内容到卡片。"""
        text = self.record.get("text_content", "")
        label = QLabel(text)
        label.setObjectName("CardContent")
        label.setWordWrap(True)
        label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        layout.addWidget(label)

    def _add_image_content(self, layout: QVBoxLayout):
        """添加图片缩略图到卡片。"""
        from utils.image_utils import create_thumbnail

        image_path = self.record.get("image_path", "")
        if not image_path:
            label = QLabel("[图片已丢失]")
            label.setObjectName("CardContent")
            layout.addWidget(label)
            return

        thumb = create_thumbnail(image_path, IMAGE_THUMB_MAX_HEIGHT)
        if thumb is None:
            label = QLabel("[无法加载图片]")
            label.setObjectName("CardContent")
            layout.addWidget(label)
            return

        img_label = QLabel()
        img_label.setPixmap(thumb)
        img_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        img_label.setCursor(Qt.CursorShape.PointingHandCursor)
        layout.addWidget(img_label)

    def mousePressEvent(self, event):
        """点击卡片 → 复制内容到剪贴板。"""
        # 不让按钮区域的点击触发复制（按钮有独立的事件处理）
        self._on_copy(self.record)

    @staticmethod
    def _format_time(iso_time: str) -> str:
        """
        将 ISO 时间字符串转换为相对时间描述。

        Args:
            iso_time: "YYYY-MM-DD HH:MM:SS.fff" 格式

        Returns:
            相对时间字符串，如 "刚刚"、"3分钟前"
        """
        try:
            dt = datetime.fromisoformat(iso_time)
        except (ValueError, TypeError):
            return iso_time

        now = datetime.now()
        diff = now - dt
        seconds = diff.total_seconds()

        if seconds < 60:
            return "刚刚"
        elif seconds < 3600:
            return f"{int(seconds // 60)}分钟前"
        elif seconds < 86400:
            return f"{int(seconds // 3600)}小时前"
        else:
            return f"{int(seconds // 86400)}天前"
