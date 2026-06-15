"""
样式常量 — 统一管理应用的色彩、尺寸和样式表。

设计参考：docs/03-UI设计规范.md
"""

# ============================================================
# 色彩常量
# ============================================================

PRIMARY_LIGHT = "#B3D9FF"
PRIMARY_MID = "#87CEEB"
PRIMARY_DARK = "#2C5F8A"

BG_WHITE = "#FFFFFF"
BG_CARD = "#F8FAFC"
BG_CARD_HOVER = "#E8F4FD"

PIN_GOLD = "#FFB347"
DELETE_RED = "#FF6B6B"

TEXT_PRIMARY = "#333333"
TEXT_SECONDARY = "#888888"

DIVIDER = "#E5E5E5"

# ============================================================
# 尺寸常量
# ============================================================

WINDOW_WIDTH = 420
WINDOW_HEIGHT = 600
WINDOW_MIN_WIDTH = 360
WINDOW_MIN_HEIGHT = 400
WINDOW_RADIUS = 12

CARD_PADDING = 12
CARD_MARGIN = 8
CARD_RADIUS = 8

IMAGE_THUMB_MAX_HEIGHT = 200


def get_main_style() -> str:
    """
    生成应用主样式表（Qt StyleSheet）。

    Returns:
        完整的 Qt 样式表字符串
    """
    return f"""
        /* ===== 主窗口 ===== */
        QWidget#MainWindow {{
            background-color: {BG_WHITE};
            border-radius: {WINDOW_RADIUS}px;
        }}

        /* ===== 搜索框 ===== */
        QLineEdit#SearchBar {{
            background-color: {BG_CARD};
            border: 2px solid {DIVIDER};
            border-radius: 20px;
            padding: 8px 16px;
            font-size: 14px;
            color: {TEXT_PRIMARY};
            margin: 10px 12px;
        }}
        QLineEdit#SearchBar:focus {{
            border-color: {PRIMARY_MID};
            background-color: {BG_WHITE};
        }}

        /* ===== 卡片 ===== */
        QFrame#CardWidget {{
            background-color: {BG_CARD};
            border: 1px solid {DIVIDER};
            border-radius: {CARD_RADIUS}px;
            margin: 4px 12px;
            padding: {CARD_PADDING}px;
        }}
        QFrame#CardWidget:hover {{
            background-color: {BG_CARD_HOVER};
            border-color: {PRIMARY_LIGHT};
        }}

        /* ===== 卡片标签 ===== */
        QLabel#CardContent {{
            color: {TEXT_PRIMARY};
            font-size: 13px;
            line-height: 1.4;
        }}
        QLabel#CardTime {{
            color: {TEXT_SECONDARY};
            font-size: 11px;
        }}

        /* ===== 按钮 ===== */
        QPushButton#PinButton, QPushButton#DeleteButton {{
            background: transparent;
            border: none;
            font-size: 14px;
            padding: 4px 8px;
            border-radius: 4px;
        }}
        QPushButton#PinButton:hover {{
            background-color: {PIN_GOLD}30;
        }}
        QPushButton#DeleteButton:hover {{
            background-color: {DELETE_RED}30;
        }}

        /* ===== 置顶区 ===== */
        QWidget#PinnedSection {{
            background-color: {PRIMARY_LIGHT}20;
            border-bottom: 1px solid {PRIMARY_LIGHT};
        }}

        /* ===== 滚动区域 ===== */
        QScrollArea {{
            border: none;
            background: transparent;
        }}
        QScrollBar:vertical {{
            background: transparent;
            width: 6px;
            margin: 0;
        }}
        QScrollBar::handle:vertical {{
            background: {DIVIDER};
            border-radius: 3px;
            min-height: 30px;
        }}
        QScrollBar::handle:vertical:hover {{
            background: {TEXT_SECONDARY};
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 0;
        }}

        /* ===== 底部状态栏 ===== */
        QWidget#StatusBar {{
            background-color: {BG_CARD};
            border-top: 1px solid {DIVIDER};
            padding: 6px 16px;
        }}
        QLabel#StatusLabel {{
            color: {TEXT_SECONDARY};
            font-size: 12px;
        }}

        /* ===== 设置按钮 ===== */
        QPushButton#SettingsButton {{
            background: transparent;
            border: none;
            color: {TEXT_SECONDARY};
            font-size: 12px;
            padding: 4px 10px;
            border-radius: 4px;
        }}
        QPushButton#SettingsButton:hover {{
            background-color: {PRIMARY_LIGHT}40;
            color: {PRIMARY_DARK};
        }}

        /* ===== 设置窗口 ===== */
        QWidget#SettingsWindow {{
            background-color: {BG_WHITE};
        }}
        QComboBox {{
            background-color: {BG_CARD};
            border: 1px solid {DIVIDER};
            border-radius: 6px;
            padding: 6px 12px;
            font-size: 13px;
            color: {TEXT_PRIMARY};
            min-width: 150px;
        }}
        QComboBox:hover {{
            border-color: {PRIMARY_MID};
        }}
        QComboBox QAbstractItemView {{
            background-color: {BG_WHITE};
            selection-background-color: {PRIMARY_LIGHT};
            border: 1px solid {DIVIDER};
        }}

        /* ===== 开关 (CheckBox) ===== */
        QCheckBox {{
            font-size: 13px;
            color: {TEXT_PRIMARY};
            spacing: 10px;
        }}
        QCheckBox::indicator {{
            width: 40px;
            height: 22px;
            border-radius: 11px;
            border: 2px solid {DIVIDER};
            background-color: {DIVIDER};
        }}
        QCheckBox::indicator:checked {{
            background-color: {PRIMARY_MID};
            border-color: {PRIMARY_MID};
        }}

        /* ===== 关于标签 ===== */
        QLabel#AboutLabel {{
            color: {TEXT_SECONDARY};
            font-size: 12px;
            padding: 10px 0;
        }}
    """
