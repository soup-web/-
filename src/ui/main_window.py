"""
主窗口 — 历史记录浏览和操作的主界面。

布局结构：
┌──────────────────────────┐
│  剪贴板历史          ✕   │  ← 标题栏（新增）
├──────────────────────────┤
│        搜索框             │
├──────────────────────────┤
│  置顶区（如有置顶项）     │
├──────────────────────────┤
│   卡片列表（可滚动）      │
├──────────────────────────┤
│  底部状态栏              │
└──────────────────────────┘
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QScrollArea, QLabel,
    QPushButton, QHBoxLayout, QFrame, QMenu, QSizeGrip,
)
from PySide6.QtCore import Qt, QPoint, QRect
from PySide6.QtGui import QFont, QAction, QCursor

from .styles import (
    WINDOW_WIDTH, WINDOW_HEIGHT, WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT,
    get_main_style, PRIMARY_DARK, TEXT_SECONDARY,
)
from .card_widget import CardWidget


class MainWindow(QWidget):
    """剪贴板历史主窗口。"""

    # 边缘检测距离（像素）
    EDGE_MARGIN = 6

    def __init__(self, data_manager, app_controller=None):
        super().__init__()

        self.data_manager = data_manager
        self._app_controller = app_controller  # 用于退出程序
        self._card_widgets: list[CardWidget] = []
        self._displayed_ids: set[int] = set()  # 当前已渲染的记录 ID 集合
        self._drag_pos: QPoint | None = None  # 窗口拖拽起始位置
        self._resize_edge: str | None = None  # 当前拖拽的窗口边缘
        self._resize_start_geom: QRect | None = None  # 拖拽开始时的窗口几何

        self._setup_ui()
        self._setup_window()

    # ================================================================
    #  窗口设置
    # ================================================================

    def _setup_window(self):
        """设置窗口属性：可调整大小、无边框、不置顶。"""
        self.setWindowTitle("剪贴板历史")
        self.resize(WINDOW_WIDTH, WINDOW_HEIGHT)
        self.setMinimumSize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)

        # 无边框工具窗口（不置顶，点击其他窗口时本窗口会退到其后）
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
        )

    # ================================================================
    #  界面初始化
    # ================================================================

    def _setup_ui(self):
        """构建完整的界面布局。"""
        self.setObjectName("MainWindow")
        self.setStyleSheet(get_main_style())

        # --- 根布局 ---
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # --- 标题栏 ---
        title_bar = self._create_title_bar()
        root_layout.addWidget(title_bar)

        # --- 搜索框 ---
        self.search_input = self._create_search_placeholder()
        root_layout.addWidget(self.search_input)

        # --- 置顶区域 ---
        self.pinned_section = QWidget()
        self.pinned_section.setObjectName("PinnedSection")
        self.pinned_layout = QVBoxLayout(self.pinned_section)
        self.pinned_layout.setContentsMargins(0, 4, 0, 4)
        self.pinned_layout.setSpacing(0)
        self.pinned_section.hide()
        root_layout.addWidget(self.pinned_section)

        # --- 卡片滚动区域 ---
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.card_container = QWidget()
        self.card_container.setObjectName("CardContainer")
        self.card_layout = QVBoxLayout(self.card_container)
        self.card_layout.setContentsMargins(0, 4, 0, 4)
        self.card_layout.setSpacing(0)
        self.card_layout.addStretch()

        self.scroll_area.setWidget(self.card_container)
        root_layout.addWidget(self.scroll_area, stretch=1)

        # --- 底部状态栏 ---
        status_bar = self._create_status_bar()
        root_layout.addWidget(status_bar)

    def _create_title_bar(self) -> QWidget:
        """创建标题栏：标题文字 + 关闭按钮。"""
        bar = QWidget()
        bar.setObjectName("TitleBar")
        bar.setFixedHeight(36)
        bar.setCursor(Qt.CursorShape.ArrowCursor)

        layout = QHBoxLayout(bar)
        layout.setContentsMargins(14, 0, 8, 0)
        layout.setSpacing(0)

        # 标题
        title = QLabel("剪贴板历史")
        title.setStyleSheet(
            f"font-size: 13px; font-weight: bold; color: {PRIMARY_DARK};"
        )
        layout.addWidget(title)

        layout.addStretch()

        # 更多操作按钮（⋮）
        more_btn = QPushButton("⋯")
        more_btn.setObjectName("MoreButton")
        more_btn.setFixedSize(28, 28)
        more_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        more_btn.setToolTip("更多操作")
        more_btn.setStyleSheet(
            f"QPushButton#MoreButton {{"
            f"  background: transparent; border: none;"
            f"  font-size: 18px; color: {TEXT_SECONDARY};"
            f"  border-radius: 14px;"
            f"}}"
            f"QPushButton#MoreButton:hover {{"
            f"  background-color: rgba(0,0,0,0.08);"
            f"}}"
        )
        more_btn.clicked.connect(self._show_more_menu)
        layout.addWidget(more_btn)

        # 关闭按钮（✕）→ 隐藏到托盘
        close_btn = QPushButton("✕")
        close_btn.setObjectName("CloseButton")
        close_btn.setFixedSize(28, 28)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setToolTip("隐藏到托盘 (Esc)")
        close_btn.setStyleSheet(
            f"QPushButton#CloseButton {{"
            f"  background: transparent; border: none;"
            f"  font-size: 16px; color: {TEXT_SECONDARY};"
            f"  border-radius: 14px;"
            f"}}"
            f"QPushButton#CloseButton:hover {{"
            f"  background-color: #FF6B6B30; color: #FF6B6B;"
            f"}}"
        )
        close_btn.clicked.connect(lambda: self.hide())
        layout.addWidget(close_btn)

        return bar

    def _create_search_placeholder(self) -> QFrame:
        """创建搜索框组件。"""
        from .search_bar import SearchBar
        search = SearchBar(on_search_changed=self.refresh_list)
        return search

    def _create_status_bar(self) -> QWidget:
        """创建底部状态栏（记录总数 + 设置入口 + 缩放手柄）。"""
        bar = QWidget()
        bar.setObjectName("StatusBar")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(14, 0, 2, 0)

        # 记录总数
        self.status_label = QLabel("共 0 条记录")
        self.status_label.setObjectName("StatusLabel")
        layout.addWidget(self.status_label)

        layout.addStretch()

        # 设置按钮
        settings_btn = QPushButton("设置")
        settings_btn.setObjectName("SettingsButton")
        settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        settings_btn.clicked.connect(self._open_settings)
        layout.addWidget(settings_btn)

        # 缩放手柄（右下角可拖拽调整窗口大小）
        grip = QSizeGrip(self)
        grip.setToolTip("拖动调整窗口大小")
        grip.setFixedSize(16, 16)
        grip.setStyleSheet(
            "QSizeGrip { background: transparent; }"
        )
        layout.addWidget(grip)

        return bar

    def _show_more_menu(self):
        """显示更多操作菜单。"""
        menu = QMenu(self)
        menu.setStyleSheet(
            f"QMenu {{"
            f"  background-color: white; border: 1px solid #E5E5E5;"
            f"  border-radius: 6px; padding: 4px;"
            f"}}"
            f"QMenu::item {{ padding: 8px 24px; font-size: 13px; }}"
            f"QMenu::item:selected {{ background-color: #E8F4FD; }}"
        )

        settings_action = menu.addAction("⚙  设置")
        settings_action.triggered.connect(self._open_settings)

        menu.addSeparator()

        quit_action = menu.addAction("退出程序")
        quit_action.triggered.connect(self._quit_app)

        # 在按钮下方弹出
        btn = self.sender()
        if btn:
            menu.exec(btn.mapToGlobal(QPoint(0, btn.height())))
        else:
            menu.exec(self.cursor().pos())

    def _quit_app(self):
        """完全退出程序。"""
        if self._app_controller:
            self._app_controller.quit()

    # ================================================================
    #  窗口拖拽 & 调整大小（无边框窗口手动实现）
    # ================================================================

    def _detect_edge(self, pos: QPoint) -> str | None:
        """检测鼠标在窗口的哪个边缘。"""
        rect = self.rect()
        m = self.EDGE_MARGIN
        on_left = pos.x() <= m
        on_right = pos.x() >= rect.width() - m
        on_top = pos.y() <= m
        on_bottom = pos.y() >= rect.height() - m

        if on_bottom and on_right:
            return "se"
        if on_bottom and on_left:
            return "sw"
        if on_top and on_right:
            return "ne"
        if on_top and on_left:
            return "nw"
        if on_bottom:
            return "s"
        if on_top:
            return "n"
        if on_right:
            return "e"
        if on_left:
            return "w"
        return None

    @staticmethod
    def _edge_cursor(edge: str | None) -> Qt.CursorShape:
        """根据边缘返回对应的鼠标样式。"""
        if edge in ("n", "s"):
            return Qt.CursorShape.SizeVerCursor
        if edge in ("e", "w"):
            return Qt.CursorShape.SizeHorCursor
        if edge in ("ne", "sw"):
            return Qt.CursorShape.SizeBDiagCursor
        if edge in ("nw", "se"):
            return Qt.CursorShape.SizeFDiagCursor
        return Qt.CursorShape.ArrowCursor

    def mousePressEvent(self, event):
        """记录拖拽起始状态（标题栏拖拽 或 边缘缩放）。"""
        pos = event.position().toPoint()

        # 判断是否在标题栏区域（只对左键拖拽响应）
        if pos.y() <= 36 and event.button() == Qt.MouseButton.LeftButton:
            # 先检查是否在边缘（角上的拉伸优先于拖拽）
            edge = self._detect_edge(pos)
            if edge:
                self._resize_edge = edge
                self._resize_start_geom = self.geometry()
            else:
                self._drag_pos = event.globalPosition().toPoint()
        else:
            # 非标题栏区域：检测是否在边缘进行缩放
            edge = self._detect_edge(pos)
            if edge and event.button() == Qt.MouseButton.LeftButton:
                self._resize_edge = edge
                self._resize_start_geom = self.geometry()
            else:
                self._drag_pos = None
                self._resize_edge = None

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        """拖拽移动窗口 或 调整窗口大小。"""
        pos = event.position().toPoint()

        # === 边缘缩放 ===
        if self._resize_edge and self._resize_start_geom:
            delta = event.globalPosition().toPoint() - self._resize_start_geom.topLeft()
            new_geom = QRect(self._resize_start_geom)

            if "e" in self._resize_edge:
                new_width = max(
                    self.minimumWidth(),
                    self._resize_start_geom.width() + delta.x()
                )
                new_geom.setWidth(new_width)
            if "w" in self._resize_edge:
                new_width = max(
                    self.minimumWidth(),
                    self._resize_start_geom.width() - delta.x()
                )
                new_geom.setWidth(new_width)
                new_geom.moveLeft(self._resize_start_geom.left() + delta.x())

            if "s" in self._resize_edge:
                new_height = max(
                    self.minimumHeight(),
                    self._resize_start_geom.height() + delta.y()
                )
                new_geom.setHeight(new_height)
            if "n" in self._resize_edge:
                new_height = max(
                    self.minimumHeight(),
                    self._resize_start_geom.height() - delta.y()
                )
                new_geom.setHeight(new_height)
                new_geom.moveTop(self._resize_start_geom.top() + delta.y())

            self.setGeometry(new_geom)
            return

        # === 标题栏拖拽 ===
        if self._drag_pos is not None and event.buttons() == Qt.MouseButton.LeftButton:
            delta = event.globalPosition().toPoint() - self._drag_pos
            self.move(self.pos() + delta)
            self._drag_pos = event.globalPosition().toPoint()
            return

        # === 鼠标悬停边缘时改变光标 ===
        if self._resize_edge is None and self._drag_pos is None:
            edge = self._detect_edge(pos)
            self.setCursor(self._edge_cursor(edge))

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        """结束拖拽/缩放。"""
        self._drag_pos = None
        self._resize_edge = None
        self._resize_start_geom = None
        self.setCursor(Qt.CursorShape.ArrowCursor)
        super().mouseReleaseEvent(event)

    # ================================================================
    #  公共方法
    # ================================================================

    def refresh_list(self, search_text: str | None = None):
        """从数据库重新加载记录并刷新卡片列表。"""
        if search_text is None:
            # 未显式传搜索词时，保留当前搜索框内容，避免刷新时清空搜索
            search_text = self.search_input.text()
        records = self.data_manager.get_records(search_text=search_text)
        self._clear_cards()
        self._displayed_ids.clear()

        if not records:
            empty_label = QLabel("暂无剪贴板历史\n复制一些内容后就会出现在这里")
            empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_label.setStyleSheet("color: #888; font-size: 13px; padding: 40px;")
            empty_label.setWordWrap(True)
            self.card_layout.insertWidget(0, empty_label)
            self._card_widgets.append(empty_label)
            self.status_label.setText("共 0 条记录")
            self.pinned_section.hide()
            return

        pinned_records = [r for r in records if r["is_pinned"]]
        normal_records = [r for r in records if not r["is_pinned"]]

        if pinned_records:
            self._render_pinned_cards(pinned_records)
            self.pinned_section.show()
        else:
            self.pinned_section.hide()

        for record in normal_records:
            card = CardWidget(
                record,
                on_copy=self._on_copy,
                on_pin=self._on_pin,
                on_delete=self._on_delete,
            )
            self.card_layout.insertWidget(self.card_layout.count() - 1, card)
            self._card_widgets.append(card)

        self._displayed_ids.update(r["id"] for r in records)
        self.status_label.setText(f"共 {len(records)} 条记录")

    def on_record_added(self, record: dict):
        """
        新增记录后的即时刷新。

        无搜索、非置顶且列表非空时增量插入新卡片；其余情况（搜索中、
        置顶、重复内容被提到最前、当前为空列表）回退到全量刷新。
        """
        if (
            self.search_input.text()
            or record.get("is_pinned")
            or record["id"] in self._displayed_ids
            or not self._displayed_ids
        ):
            self.refresh_list()
            return

        self._prepend_card(record)

    def _prepend_card(self, record: dict):
        """在普通卡片区顶部插入一张新卡片（增量刷新）。"""
        card = CardWidget(
            record,
            on_copy=self._on_copy,
            on_pin=self._on_pin,
            on_delete=self._on_delete,
        )
        # 插入到索引 0，即普通卡片区最顶部（stretch 在布局末尾，不受影响）
        self.card_layout.insertWidget(0, card)
        self._card_widgets.append(card)
        self._displayed_ids.add(record["id"])
        self.status_label.setText(f"共 {len(self._displayed_ids)} 条记录")

    def show_and_focus(self):
        """显示窗口并聚焦搜索框。"""
        self.show()
        self.raise_()
        self.activateWindow()
        self.refresh_list()
        self.search_input.setFocus()

    # ================================================================
    #  事件处理
    # ================================================================

    def closeEvent(self, event):
        """窗口关闭时隐藏到托盘，而非退出。"""
        event.ignore()
        self.hide()

    def keyPressEvent(self, event):
        """Esc 键隐藏窗口。"""
        if event.key() == Qt.Key.Key_Escape:
            self.hide()
        else:
            super().keyPressEvent(event)

    # ================================================================
    #  内部方法
    # ================================================================

    def _render_pinned_cards(self, records: list):
        """在置顶区域渲染置顶卡片。"""
        while self.pinned_layout.count():
            item = self.pinned_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for record in records:
            card = CardWidget(
                record,
                on_copy=self._on_copy,
                on_pin=self._on_pin,
                on_delete=self._on_delete,
            )
            self.pinned_layout.addWidget(card)
            self._card_widgets.append(card)

    def _clear_cards(self):
        """清除所有卡片组件。"""
        while self.pinned_layout.count():
            item = self.pinned_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        while self.card_layout.count() > 1:
            item = self.card_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        self._card_widgets.clear()

    def _on_copy(self, record: dict):
        """卡片点击：复制内容到剪贴板（不自动隐藏，不触发重排）。"""
        from PySide6.QtWidgets import QApplication
        from PySide6.QtGui import QPixmap

        clipboard = QApplication.instance().clipboard()
        wrote = False

        if record["content_type"] == "text":
            clipboard.setText(record["text_content"])
            wrote = True
        elif record["content_type"] == "image" and record["image_path"]:
            pixmap = QPixmap(record["image_path"])
            if not pixmap.isNull():
                clipboard.setPixmap(pixmap)
                wrote = True

        # 应用自身回填：同步监听器基线，避免被当作新复制而提到最前
        if wrote and self._app_controller:
            self._app_controller.on_self_copy()

    def _on_pin(self, record: dict):
        """置顶/取消置顶回调。"""
        self.data_manager.toggle_pin(record["id"])
        self.refresh_list()

    def _on_delete(self, record: dict):
        """删除记录回调。"""
        from PySide6.QtWidgets import QMessageBox

        reply = QMessageBox.question(
            self,
            "确认删除",
            "确定要删除这条记录吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.data_manager.delete_record(record["id"])
            self.refresh_list()

    def _open_settings(self):
        """打开设置窗口。"""
        from .settings_window import SettingsWindow
        self._settings_win = SettingsWindow(
            self.data_manager,
            on_settings_changed=self._on_settings_changed,
            on_hotkey_changed=self._on_hotkey_changed,
        )
        self._settings_win.show()

    def _on_hotkey_changed(self, hotkey_str: str) -> bool:
        """快捷键变更回调：转发给 AppController。"""
        if self._app_controller:
            return self._app_controller.change_hotkey(hotkey_str)
        return False

    def _on_settings_changed(self):
        """设置变更后的回调。"""
        days_str = self.data_manager.get_setting("storage_days", "3")
        try:
            days = int(days_str)
            self.data_manager.clean_expired(days)
        except ValueError:
            pass
        self.refresh_list()
