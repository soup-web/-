"""
数据管理层 — 封装所有 SQLite 数据库操作。

职责：
- 创建/迁移数据库表结构
- 剪贴板记录的增删改查
- 设置项的读写
- 过期记录的自动清理
"""

import os
import sqlite3
import hashlib
import shutil
from datetime import datetime, timedelta
from threading import Lock


class DataManager:
    """
    剪贴板数据管理器。

    所有数据存储在 %APPDATA%/ClipboardHistory/ 下：
    - clipboard.db   — SQLite 数据库
    - images/        — 图片文件目录
    """

    def __init__(self, data_dir: str | None = None):
        """
        初始化数据库连接，创建数据目录和表结构。

        Args:
            data_dir: 数据存储目录。为 None 时使用默认路径
                      %APPDATA%/ClipboardHistory
        """
        if data_dir is None:
            data_dir = os.path.join(os.environ["APPDATA"], "ClipboardHistory")
        self._data_dir = data_dir
        self._images_dir = os.path.join(self._data_dir, "images")
        self._db_path = os.path.join(self._data_dir, "clipboard.db")

        # 确保目录存在
        os.makedirs(self._images_dir, exist_ok=True)

        # 线程安全锁，保护数据库写操作
        self._lock = Lock()

        # 初始化数据库连接和表结构
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")  # WAL 模式提高并发性能
        self._ensure_tables()

    def _ensure_tables(self):
        """创建数据库表（如果不存在）。"""
        with self._lock:
            self._conn.executescript("""
                CREATE TABLE IF NOT EXISTS clipboard_records (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    content_type    TEXT    NOT NULL,   -- 'text' 或 'image'
                    text_content    TEXT,               -- 文字内容
                    image_path      TEXT,               -- 图片文件路径
                    created_at      TEXT    NOT NULL,   -- ISO 格式时间戳
                    is_pinned       INTEGER DEFAULT 0,  -- 是否置顶 (0/1)
                    pinned_at       TEXT,               -- 置顶时间
                    data_hash       TEXT    NOT NULL    -- 内容哈希 (去重用)
                );

                CREATE TABLE IF NOT EXISTS settings (
                    key   TEXT PRIMARY KEY,
                    value TEXT
                );

                -- 索引加速查询
                CREATE INDEX IF NOT EXISTS idx_records_created
                    ON clipboard_records(created_at DESC);

                CREATE INDEX IF NOT EXISTS idx_records_pinned
                    ON clipboard_records(is_pinned, pinned_at DESC);

                CREATE INDEX IF NOT EXISTS idx_records_hash
                    ON clipboard_records(data_hash);
            """)
            self._conn.commit()

    # ================================================================
    #  记录写入
    # ================================================================

    def add_text_record(self, text: str) -> dict | None:
        """
        添加一条文字记录。

        若内容已存在（哈希重复），不重复插入，而是更新时间戳将其提到最前。

        Args:
            text: 剪贴板中的文字内容

        Returns:
            完整记录字典；内容为空等异常情况返回 None
        """
        data_hash = self._hash_text(text)
        now = datetime.now().isoformat(sep=" ", timespec="milliseconds")

        with self._lock:
            existing = self._conn.execute(
                "SELECT id FROM clipboard_records WHERE data_hash = ? LIMIT 1",
                (data_hash,),
            ).fetchone()

            if existing:
                # 内容已存在：更新时间戳，将其提到最前
                self._conn.execute(
                    "UPDATE clipboard_records SET created_at = ? WHERE data_hash = ?",
                    (now, data_hash),
                )
                self._conn.commit()
            else:
                self._conn.execute(
                    """INSERT INTO clipboard_records
                       (content_type, text_content, created_at, data_hash)
                       VALUES ('text', ?, ?, ?)""",
                    (text, now, data_hash),
                )
                self._conn.commit()

        return self._get_record_by_hash(data_hash)

    def add_image_record(self, image_bytes: bytes) -> dict | None:
        """
        添加一条图片记录。

        若图片已存在（哈希重复），不重复插入，而是更新时间戳将其提到最前。

        Args:
            image_bytes: 图片原始字节数据

        Returns:
            完整记录字典；图片数据为空等异常情况返回 None
        """
        data_hash = self._hash_bytes(image_bytes)
        now = datetime.now().isoformat(sep=" ", timespec="milliseconds")

        with self._lock:
            existing = self._conn.execute(
                "SELECT id FROM clipboard_records WHERE data_hash = ? LIMIT 1",
                (data_hash,),
            ).fetchone()

            if existing:
                # 图片已存在：更新时间戳，不重复写图片文件
                self._conn.execute(
                    "UPDATE clipboard_records SET created_at = ? WHERE data_hash = ?",
                    (now, data_hash),
                )
                self._conn.commit()
                return self._get_record_by_hash(data_hash)

        # 新图片：先写文件，再插入数据库
        filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}_{data_hash[:8]}.png"
        image_path = os.path.join(self._images_dir, filename)

        with open(image_path, "wb") as f:
            f.write(image_bytes)

        with self._lock:
            self._conn.execute(
                """INSERT INTO clipboard_records
                   (content_type, image_path, created_at, data_hash)
                   VALUES ('image', ?, ?, ?)""",
                (image_path, now, data_hash),
            )
            self._conn.commit()

        return self._get_record_by_hash(data_hash)

    # ================================================================
    #  记录查询
    # ================================================================

    def get_records(self, search_text: str = "", limit: int = 5000):
        """
        获取记录列表。

        排序规则：
        - 置顶的记录排在前面（按置顶时间降序）
        - 非置顶的记录按创建时间降序

        Args:
            search_text: 可选的搜索关键词（仅对文字记录模糊匹配）
            limit: 最大返回条数

        Returns:
            字典列表，每个字典包含一条记录的完整信息
        """
        if search_text:
            # 有搜索条件时，只匹配文字记录
            with self._lock:
                cursor = self._conn.execute(
                    """SELECT * FROM clipboard_records
                       WHERE content_type = 'text'
                         AND text_content LIKE ?
                       ORDER BY is_pinned DESC, pinned_at DESC, created_at DESC
                       LIMIT ?""",
                    (f"%{search_text}%", limit),
                )
                return [dict(row) for row in cursor.fetchall()]
        else:
            # 无搜索条件时，返回全部记录
            with self._lock:
                cursor = self._conn.execute(
                    """SELECT * FROM clipboard_records
                       ORDER BY is_pinned DESC, pinned_at DESC, created_at DESC
                       LIMIT ?""",
                    (limit,),
                )
                return [dict(row) for row in cursor.fetchall()]

    def get_record_count(self) -> int:
        """返回当前记录总数。"""
        cursor = self._conn.execute("SELECT COUNT(*) FROM clipboard_records")
        return cursor.fetchone()[0]

    # ================================================================
    #  记录操作
    # ================================================================

    def delete_record(self, record_id: int):
        """
        删除一条记录。
        图片记录会同时删除对应的图片文件。
        """
        # 先查出记录，获取图片路径
        row = self._conn.execute(
            "SELECT * FROM clipboard_records WHERE id = ?", (record_id,)
        ).fetchone()

        if row is None:
            return

        with self._lock:
            self._conn.execute(
                "DELETE FROM clipboard_records WHERE id = ?", (record_id,)
            )
            self._conn.commit()

        # 如果是图片记录，删除图片文件
        if row["content_type"] == "image" and row["image_path"]:
            try:
                os.remove(row["image_path"])
            except OSError:
                pass  # 文件已不存在，忽略

    def toggle_pin(self, record_id: int) -> bool:
        """
        切换记录的置顶状态。

        Args:
            record_id: 记录 ID

        Returns:
            新的置顶状态（True=已置顶, False=已取消）
        """
        row = self._conn.execute(
            "SELECT is_pinned FROM clipboard_records WHERE id = ?", (record_id,)
        ).fetchone()

        if row is None:
            return False

        new_pin = 0 if row["is_pinned"] else 1
        pinned_at = datetime.now().isoformat(sep=" ", timespec="milliseconds") if new_pin else None

        with self._lock:
            self._conn.execute(
                "UPDATE clipboard_records SET is_pinned = ?, pinned_at = ? WHERE id = ?",
                (new_pin, pinned_at, record_id),
            )
            self._conn.commit()

        return bool(new_pin)

    # ================================================================
    #  过期清理
    # ================================================================

    def clean_expired(self, days: int):
        """
        删除超过指定天数的非置顶记录。
        图片记录同步删除图片文件。

        Args:
            days: 保留天数（删除 created_at 早于 now - days 的记录）
        """
        cutoff = (datetime.now() - timedelta(days=days)).isoformat(
            sep=" ", timespec="milliseconds"
        )

        # 查出所有待删除的图片记录，以便删除图片文件
        image_rows = self._conn.execute(
            """SELECT id, image_path FROM clipboard_records
               WHERE is_pinned = 0
                 AND content_type = 'image'
                 AND created_at < ?""",
            (cutoff,),
        ).fetchall()

        # 删除图片文件
        for row in image_rows:
            if row["image_path"]:
                try:
                    os.remove(row["image_path"])
                except OSError:
                    pass

        # 删除数据库记录
        with self._lock:
            self._conn.execute(
                """DELETE FROM clipboard_records
                   WHERE is_pinned = 0 AND created_at < ?""",
                (cutoff,),
            )
            self._conn.commit()

    # ================================================================
    #  设置管理
    # ================================================================

    def get_setting(self, key: str, default=None) -> str:
        """
        读取一项设置。

        Args:
            key: 设置键名
            default: 默认值

        Returns:
            设置值，不存在时返回 default
        """
        row = self._conn.execute(
            "SELECT value FROM settings WHERE key = ?", (key,)
        ).fetchone()
        return row["value"] if row else default

    def set_setting(self, key: str, value: str):
        """
        写入一项设置（存在则更新，不存在则插入）。

        Args:
            key: 设置键名
            value: 设置值
        """
        with self._lock:
            self._conn.execute(
                """INSERT INTO settings (key, value) VALUES (?, ?)
                   ON CONFLICT(key) DO UPDATE SET value = excluded.value""",
                (key, value),
            )
            self._conn.commit()

    # ================================================================
    #  辅助方法
    # ================================================================

    def _get_record_by_hash(self, data_hash: str) -> dict | None:
        """按哈希查询完整记录，不存在时返回 None。"""
        row = self._conn.execute(
            "SELECT * FROM clipboard_records WHERE data_hash = ? ORDER BY created_at DESC LIMIT 1",
            (data_hash,),
        ).fetchone()
        return dict(row) if row else None

    @staticmethod
    def _hash_text(text: str) -> str:
        """计算文字内容的 SHA-256 哈希。"""
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    @staticmethod
    def _hash_bytes(data: bytes) -> str:
        """计算二进制内容的 SHA-256 哈希。"""
        return hashlib.sha256(data).hexdigest()

    def close(self):
        """关闭数据库连接。"""
        self._conn.close()
