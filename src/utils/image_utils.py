"""
图片处理工具 — 使用 PySide6 QPixmap/QImage 处理剪贴板图片。

功能：
- 从 QPixmap 转为 PNG 字节数据
- 计算图片内容哈希（用于去重）
- 生成缩略图
"""

import hashlib
from PySide6.QtGui import QPixmap, QImage
from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt


def pixmap_to_bytes(pixmap: QPixmap) -> bytes:
    """
    将 QPixmap 转换为 PNG 格式的字节数据。

    Args:
        pixmap: 图片数据

    Returns:
        PNG 格式的 bytes
    """
    image = pixmap.toImage()
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return buffer.data().data()


def compute_pixmap_hash(pixmap: QPixmap) -> str:
    """
    计算图片内容的 SHA-256 哈希值，用于去重。

    Args:
        pixmap: 图片数据

    Returns:
        SHA-256 十六进制哈希字符串
    """
    data = pixmap_to_bytes(pixmap)
    return hashlib.sha256(data).hexdigest()


def create_thumbnail(image_path: str, max_height: int = 200) -> QPixmap | None:
    """
    从图片文件路径生成缩略图。

    Args:
        image_path: 原图文件路径
        max_height: 缩略图最大高度（像素），保持宽高比

    Returns:
        缩略图 QPixmap，加载失败返回 None
    """
    pixmap = QPixmap(image_path)
    if pixmap.isNull():
        return None

    if pixmap.height() > max_height:
        scaled = pixmap.scaledToHeight(
            max_height, Qt.TransformationMode.SmoothTransformation
        )
        return scaled

    return pixmap
