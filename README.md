# 📋 历史剪贴板 (Clipboard History)

一个运行在 Windows 上的轻量级剪贴板管理工具，自动记录你复制的所有文字和图片内容，随时查看、搜索和再次使用。

---

## ✨ 功能

- 🔍 **自动记录** — 后台静默监听剪贴板，保存文字和图片
- ⌨️ **全局热键** — `Ctrl+Shift+V` 一键唤出历史窗口
- 📝 **文字卡片** — 完整展示复制内容，点击即可重新复制
- 🖼️ **图片缩略图** — 复制的图片以缩略图预览展示
- 📌 **置顶功能** — 重要记录固定在列表顶部
- 🔎 **实时搜索** — 输入关键词快速过滤历史记录
- ⏱️ **存储期限** — 可设置 1/3/5/7/30 天，过期自动清理
- 🚀 **开机自启** — 可选随系统启动，无需手动打开
- 🎨 **淡蓝色主题** — 简洁直观的卡片式界面
- 🔒 **本地存储** — 所有数据仅保存在本机，不上传任何服务器

## 🖥️ 运行环境

- Windows 10 / Windows 11（64 位）
- Python 3.10+

## 📦 安装与运行

```bash
# 1. 克隆仓库
git clone https://github.com/你的用户名/ClipboardHistory.git
cd ClipboardHistory

# 2. 创建虚拟环境
python -m venv .venv

# 3. 安装依赖
.venv\Scripts\pip install -r requirements.txt

# 4. 运行
.venv\Scripts\pythonw.exe src\main.py
```

> 💡 双击项目目录下的 `启动剪贴板.vbs` 可以静默启动（无命令行窗口）。

## 🎮 使用方式

| 操作 | 方式 |
|------|------|
| 启动程序 | 双击桌面 `剪贴板历史.vbs` |
| 唤出窗口 | `Ctrl + Shift + V` |
| 隐藏窗口 | 点 `✕` 或按 `Esc` |
| 复制记录 | 点击卡片 |
| 置顶/取消 | 点击卡片上的「置顶」按钮 |
| 删除记录 | 点击卡片上的「删除」按钮 |
| 搜索记录 | 顶部搜索框输入关键词 |
| 调整窗口 | 拖拽窗口边缘或四角 |
| 退出程序 | 点 `⋯` → 退出程序 |

## 🏗️ 技术栈

| 层级 | 技术 |
|------|------|
| UI 框架 | PySide6 (Qt 6) |
| 数据库 | SQLite3 |
| 图片处理 | QPixmap / QImage |
| 打包 | PyInstaller |
| 语言 | Python 3.10+ |

## 📁 项目结构

```
ClipboardHistory/
├── src/
│   ├── main.py              # 应用入口
│   ├── app.py               # 主控制器（模块串联）
│   ├── data_manager.py      # 数据库操作层
│   ├── clipboard_monitor.py # 剪贴板监听服务
│   ├── ui/
│   │   ├── main_window.py   # 主窗口
│   │   ├── card_widget.py   # 卡片组件
│   │   ├── search_bar.py    # 搜索栏
│   │   ├── settings_window.py # 设置窗口
│   │   ├── system_tray.py   # 系统托盘
│   │   └── styles.py        # 样式常量
│   └── utils/
│       ├── hotkey.py        # 全局热键（Windows API）
│       ├── auto_start.py    # 开机自启管理
│       └── image_utils.py   # 图片处理工具
├── tests/                   # 单元测试
├── docs/                    # 设计文档
├── dev-logs/                # 开发日志
├── requirements.txt         # Python 依赖
└── README.md
```

## 📖 文档

| 文档 | 说明 |
|------|------|
| [需求规格说明书](docs/01-需求规格说明书.md) | 功能与非功能需求 |
| [技术架构设计](docs/02-技术架构设计.md) | 技术选型与数据库设计 |
| [UI 设计规范](docs/03-UI设计规范.md) | 色彩、布局、交互规范 |
| [开发执行计划](docs/04-开发执行计划.md) | 分阶段开发计划 |

## 📝 数据存储

所有数据存储在 `%APPDATA%\ClipboardHistory\` 目录下：

- `clipboard.db` — SQLite 数据库
- `images\` — 图片文件

数据完全本地化，无需网络连接。

## 📄 License

MIT License
