"""
数据层单元测试 — 验证 DataManager 的所有数据库操作。

使用临时目录隔离测试数据，不影响真实数据。
"""

import os
import sys
import time
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from data_manager import DataManager


def test_add_text_record():
    """测试添加文字记录（含去重提到最前）。"""
    tmpdir = tempfile.mkdtemp()
    try:
        dm = DataManager(data_dir=tmpdir)
        r1 = dm.add_text_record("Hello World")
        assert r1 is not None and r1["text_content"] == "Hello World"
        # 重复内容不新增，而是更新时间戳提到最前
        r2 = dm.add_text_record("Hello World")
        assert r2 is not None and r2["id"] == r1["id"]
        assert dm.get_record_count() == 1
        dm.add_text_record("Another text")
        assert dm.get_record_count() == 2
        dm.close()
    finally:
        _cleanup_tmpdir(tmpdir)


def test_add_image_record():
    """测试添加图片记录（含去重提到最前）。"""
    tmpdir = tempfile.mkdtemp()
    try:
        dm = DataManager(data_dir=tmpdir)
        fake_image = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100
        r1 = dm.add_image_record(fake_image)
        assert r1 is not None and r1["content_type"] == "image"
        # 重复图片不新增，而是更新时间戳提到最前
        r2 = dm.add_image_record(fake_image)
        assert r2 is not None and r2["id"] == r1["id"]
        assert dm.get_record_count() == 1
        dm.close()
    finally:
        _cleanup_tmpdir(tmpdir)


def test_duplicate_moves_to_front():
    """测试重复内容被提到最前（更新时间戳）。"""
    tmpdir = tempfile.mkdtemp()
    try:
        dm = DataManager(data_dir=tmpdir)
        dm.add_text_record("First")
        time.sleep(0.02)
        dm.add_text_record("Second")
        # 重新复制"First"，应被提到最前
        time.sleep(0.02)
        dm.add_text_record("First")

        records = dm.get_records()
        non_pinned = [r for r in records if not r["is_pinned"]]
        assert non_pinned[0]["text_content"] == "First"
        assert dm.get_record_count() == 2
        dm.close()
    finally:
        _cleanup_tmpdir(tmpdir)


def test_get_records():
    """测试记录查询和搜索排序。"""
    tmpdir = tempfile.mkdtemp()
    try:
        dm = DataManager(data_dir=tmpdir)

        dm.add_text_record("First")
        time.sleep(0.02)
        dm.add_text_record("Second")
        time.sleep(0.02)
        dm.add_text_record("Third with keyword")

        records = dm.get_records()
        assert len(records) >= 3, f"Expected >=3 records, got {len(records)}"

        # 搜索
        results = dm.get_records(search_text="keyword")
        assert len(results) == 1
        assert "keyword" in results[0]["text_content"]

        # 降序排列：最新记录在最前面
        all_records = dm.get_records()
        texts = [r["text_content"] for r in all_records if r["is_pinned"] == 0]
        # 按时间降序，"Third with keyword" 应该最早出现
        assert texts[0] == "Third with keyword", f"Expected Third first, got {texts}"
        dm.close()
    finally:
        _cleanup_tmpdir(tmpdir)


def test_pin_toggle():
    """测试置顶/取消置顶。"""
    tmpdir = tempfile.mkdtemp()
    try:
        dm = DataManager(data_dir=tmpdir)

        dm.add_text_record("Pin me")
        record_id = dm.get_records()[0]["id"]

        assert dm.toggle_pin(record_id) is True
        records = dm.get_records()
        assert records[0]["id"] == record_id
        assert records[0]["is_pinned"] == 1

        assert dm.toggle_pin(record_id) is False
        dm.close()
    finally:
        _cleanup_tmpdir(tmpdir)


def test_delete_record():
    """测试删除记录。"""
    tmpdir = tempfile.mkdtemp()
    try:
        dm = DataManager(data_dir=tmpdir)

        dm.add_text_record("To be deleted")
        dm.add_text_record("Keep me")
        assert dm.get_record_count() == 2

        record_id = [r for r in dm.get_records()
                     if "deleted" in r["text_content"]][0]["id"]
        dm.delete_record(record_id)
        assert dm.get_record_count() == 1
        dm.close()
    finally:
        _cleanup_tmpdir(tmpdir)


def test_settings():
    """测试设置读写。"""
    tmpdir = tempfile.mkdtemp()
    try:
        dm = DataManager(data_dir=tmpdir)

        assert dm.get_setting("nonexistent", "default") == "default"
        dm.set_setting("storage_days", "3")
        assert dm.get_setting("storage_days") == "3"
        dm.set_setting("storage_days", "7")
        assert dm.get_setting("storage_days") == "7"
        dm.close()
    finally:
        _cleanup_tmpdir(tmpdir)


def test_clean_expired():
    """测试过期清理：365天不删除记录。"""
    tmpdir = tempfile.mkdtemp()
    try:
        dm = DataManager(data_dir=tmpdir)
        dm.add_text_record("Recent record")
        count_before = dm.get_record_count()
        dm.clean_expired(days=365)
        assert dm.get_record_count() == count_before
        dm.close()
    finally:
        _cleanup_tmpdir(tmpdir)


def test_record_count():
    """测试记录总数统计。"""
    tmpdir = tempfile.mkdtemp()
    try:
        dm = DataManager(data_dir=tmpdir)
        assert dm.get_record_count() == 0
        dm.add_text_record("A")
        dm.add_text_record("B")
        dm.add_text_record("C")
        assert dm.get_record_count() == 3
        dm.close()
    finally:
        _cleanup_tmpdir(tmpdir)


def _cleanup_tmpdir(path: str):
    """安全清理临时目录。"""
    import shutil
    try:
        shutil.rmtree(path, ignore_errors=True)
    except Exception:
        pass  # 忽略清理时的权限错误


if __name__ == "__main__":
    test_add_text_record()
    print("  [PASS] test_add_text_record")

    test_add_image_record()
    print("  [PASS] test_add_image_record")

    test_duplicate_moves_to_front()
    print("  [PASS] test_duplicate_moves_to_front")

    test_get_records()
    print("  [PASS] test_get_records")

    test_pin_toggle()
    print("  [PASS] test_pin_toggle")

    test_delete_record()
    print("  [PASS] test_delete_record")

    test_settings()
    print("  [PASS] test_settings")

    test_clean_expired()
    print("  [PASS] test_clean_expired")

    test_record_count()
    print("  [PASS] test_record_count")

    print("\n===== All 9 DataManager tests passed! =====")
