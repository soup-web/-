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

# 缩略图内存缓存：键为 (image_path, max_height)，避免每次刷新都重新加载缩放图片
_thumbnail_cache: dict[tuple[str, int], QPixmap] = {}
_THUMBNAIL_CACHE_MAX = 256  # 缓存上限，超出后淘汰最早插入的一项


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

    带内存缓存：同一图片的缩略图只生成一次，后续直接复用，避免列表
    刷新时反复加载缩放图片造成卡顿。

    Args:
        image_path: 原图文件路径
        max_height: 缩略图最大高度（像素），保持宽高比

    Returns:
        缩略图 QPixmap，加载失败返回 None
    """
    key = (image_path, max_height)
    cached = _thumbnail_cache.get(key)
    if cached is not None:
        return cached

    pixmap = QPixmap(image_path)
    if pixmap.isNull():
        return None

    if pixmap.height() > max_height:
        pixmap = pixmap.scaledToHeight(
            max_height, Qt.TransformationMode.SmoothTransformation
        )

    # 写入缓存（超出上限时先淘汰最早插入的一项）
    if len(_thumbnail_cache) >= _THUMBNAIL_CACHE_MAX:
        _thumbnail_cache.pop(next(iter(_thumbnail_cache)), None)
    _thumbnail_cache[key] = pixmap

    return pixmap
