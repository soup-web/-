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
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QMenu,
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
        label.setCursor(Qt.CursorShape.PointingHandCursor)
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
        """左键点击卡片 → 复制；右键点击 → 弹出操作菜单。"""
        if event.button() == Qt.MouseButton.LeftButton:
            # 按钮区域由按钮自身处理，不会走到这里
            self._on_copy(self.record)
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
            self._show_context_menu(event.globalPosition().toPoint())
            event.accept()
        else:
            super().mousePressEvent(event)

    def _show_context_menu(self, global_pos):
        """右键弹出操作菜单：复制 / 置顶 / 删除。"""
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu { background-color: white; border: 1px solid #E5E5E5;"
            " border-radius: 6px; padding: 4px; }"
            "QMenu::item { padding: 8px 24px; font-size: 13px; }"
            "QMenu::item:selected { background-color: #E8F4FD; }"
        )

        copy_action = menu.addAction("复制")
        pin_text = "取消置顶" if self.record.get("is_pinned") else "置顶"
        pin_action = menu.addAction(pin_text)
        menu.addSeparator()
        delete_action = menu.addAction("删除")

        chosen = menu.exec(global_pos)
        if chosen == copy_action:
            self._on_copy(self.record)
        elif chosen == pin_action:
            self._on_pin(self.record)
        elif chosen == delete_action:
            self._on_delete(self.record)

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
