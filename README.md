# Quick Launcher

<div align="center">
  <img src="resources/icons/QuickLauncher.png" alt="Quick Launcher Logo" width="128" height="128">
  <h3>轻量级、高效的桌面快捷方式管理工具</h3>
  <p>让您能够快速访问常用的应用程序和网站</p>
  
  <br>
  
  <a href="#功能特点">
    <img src="https://img.shields.io/badge/功能-丰富-blue?style=for-the-badge" alt="功能丰富">
  </a>
  <a href="#技术栈">
    <img src="https://img.shields.io/badge/Python-3.8%2B-green?style=for-the-badge" alt="Python 3.8+">
  </a>
  <a href="#安装方法">
    <img src="https://img.shields.io/badge/安装-简单-yellow?style=for-the-badge" alt="安装简单">
  </a>
  <a href="#许可证">
    <img src="https://img.shields.io/badge/许可证-MIT-red?style=for-the-badge" alt="MIT许可证">
  </a>
</div>

## 🚀 功能特点

- **快速访问**：通过简洁的网格界面快速启动常用应用和网站
- **双重功能**：支持添加网页链接和本地程序快捷方式
- **自动图标获取**：智能识别并自动获取网页favicon和程序exe图标
- **数据持久化**：自动保存所有快捷方式配置到本地JSON文件
- **拖拽排序**：支持通过鼠标拖拽重新排列快捷方式顺序
- **响应式设计**：窗口大小变化时自动调整网格布局
- **右键菜单**：支持编辑、删除快捷方式等操作
- **缓存管理**：智能管理图标缓存，节省空间

## 🛠️ 技术栈

- **前端框架**：PyQt6（现代化桌面应用界面）
- **编程语言**：Python 3.8+
- **异步支持**：asyncio + qasync（非阻塞UI操作）
- **网络请求**：aiohttp（异步网页图标获取）
- **文件操作**：标准库os, json, pathlib
- **图标处理**：PyQt6.QtGui（图标管理与显示）
- **打包工具**：PyInstaller（生成独立可执行文件）

## 📦 安装方法

### 方式一：从源码安装

```bash
# 克隆仓库
git clone https://github.com/chrisveon/quick_launcher.git
cd quick_launcher

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows
venv\Scripts\activate
# Linux/MacOS
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 运行应用
python main.py
```

### 方式二：使用打包好的可执行文件

1. 前往 [Releases](https://github.com/chrisveon/quick_launcher/releases) 页面
2. 下载最新版本的发布包
3. 解压文件
4. 运行 `QuickLauncher.exe`（Windows）或对应平台的可执行文件

## 📖 使用说明

### 添加快捷方式

1. 点击界面上的「添加」按钮
2. 选择快捷方式类型（应用程序或网页）
3. 输入名称和路径/URL
4. 点击「确定」保存

### 管理快捷方式

- **点击图标**：启动对应的应用或打开网页
- **右键菜单**：编辑或删除快捷方式
- **拖拽排序**：通过鼠标拖拽快捷方式图标到目标位置，重新排列顺序

### 自定义设置

- 网格列数调整（2-8列）
- 图标大小调整（32-128像素）
- 图标缓存自动管理

## 📁 项目结构

```
quick_launcher/
├── main.py                  # 应用程序入口，异步事件循环管理
├── config.py                # 配置管理模块，数据持久化
├── shortcut_manager.py      # 快捷方式管理核心模块
├── icon_fetcher.py          # 图标获取和缓存模块
├── ui/
│   ├── main_window.py       # 主窗口UI实现
│   ├── add_dialog.py        # 添加快捷方式对话框
│   └── settings_dialog.py   # 设置对话框
├── utils/
│   ├── file_utils.py        # 文件操作工具函数
│   └── web_utils.py         # 网络请求和网页解析工具
├── resources/
│   └── icons/               # 内置图标资源
├── logs/                    # 日志文件目录
├── config/                  # 配置和缓存目录
│   ├── config.json          # 配置文件
│   └── cache/               # 图标缓存目录
├── requirements.txt         # 项目依赖列表
├── quick_launcher.spec      # PyInstaller打包配置
└── README.md                # 项目说明文档
```

## 🧩 核心功能模块

### 1. 配置管理（config.py）

- 提供统一的配置读写接口
- 支持线程安全的配置操作
- 实现自动目录创建和配置验证
- 提供原子性文件保存机制，防止文件损坏

### 2. 快捷方式管理（shortcut_manager.py）

- 快捷方式的增删改查操作
- 图标缓存管理
- 设置参数验证和更新
- 支持快捷方式顺序调整

### 3. 图标获取（icon_fetcher.py）

- 异步网页图标获取和缓存
- 程序文件图标提取
- 内存缓存和文件缓存双重优化
- 自动清理过期缓存，控制缓存大小

### 4. 用户界面（ui/）

- 主窗口实现网格布局和响应式设计
- 添加对话框支持网页和程序类型
- 右键菜单提供快捷操作
- 支持拖拽排序功能

## 🖥️ 系统要求

- **操作系统**：Windows 10/11、macOS 或 Linux
- **Python版本**：Python 3.8 或更高版本
- **依赖**：PyQt6、aiohttp、qasync等（详见requirements.txt）
- **权限**：写入配置和缓存文件的权限

## 🤝 贡献指南

欢迎贡献代码！请遵循以下步骤：

1. Fork 仓库
2. 创建您的特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交您的更改 (`git commit -m 'Add some amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 开启一个 Pull Request

## 🐛 问题反馈

如有任何问题或建议，请在 [GitHub Issues](https://github.com/chrisveon/quick_launcher/issues) 中提交。

## ⚠️ 注意事项

- 首次启动时会自动创建必要的目录和配置文件
- 应用程序会在logs目录下记录运行日志，便于排查问题
- 缓存目录默认限制为100MB，超过后会自动清理最旧的缓存文件

## 📄 许可证

本项目采用 MIT 许可证 - 详情请查看 [LICENSE](LICENSE) 文件

## 📞 联系方式

- 项目地址：[https://github.com/chrisveon/quick_launcher](https://github.com/chrisveon/quick_launcher)
- 报告问题：[https://github.com/chrisveon/quick_launcher/issues](https://github.com/chrisveon/quick_launcher/issues)

---

<div align="center">
  <p>⭐ 如果您喜欢这个项目，请给它一个Star！</p>
</div>