"""
历史剪贴板 - 应用入口

启动剪贴板管理应用，初始化系统托盘和后台服务。

用法：
    python src/main.py
"""

import sys
import os

# 确保 src 目录在搜索路径中，保证各模块可以相互导入
_src_dir = os.path.dirname(os.path.abspath(__file__))
if _src_dir not in sys.path:
    sys.path.insert(0, _src_dir)


def main():
    """应用主入口函数。"""
    from app import AppController

    controller = AppController()
    controller.run()


if __name__ == "__main__":
    main()
