# -*- mode: python ; coding: utf-8 -*-

import os
import sys

block_cipher = None

# 获取当前工作目录
current_dir = os.getcwd()

# 图标文件的绝对路径
ICON_PATH = os.path.join(current_dir, 'resources', 'icons', 'QuickLauncher.ico')

# 分析项目文件
a = Analysis(
    ['main.py'],
    pathex=[os.getcwd()],
    binaries=[],
    # 让PyInstaller自动处理Python DLL的包含
    datas=[
        ('config.py', '.'),
        ('resources', 'resources'),
        ('ui', 'ui'),
        ('utils', 'utils'),
        ('icon_fetcher.py', '.'),
        ('shortcut_manager.py', '.'),
        ('main.py', '.'),
    ],
    hiddenimports=[
        'PyQt6',
        'PyQt6.QtWidgets',
        'PyQt6.QtCore',
        'PyQt6.QtGui',
        'aiohttp',
        'aiofiles',
        'beautifulsoup4',
        'qasync',
        'PIL',
        'PIL.Image',
        'PIL.ImageQt',
        'asyncio',
        'ssl',
        'urllib',
        'bs4',
        'config',
        'shortcut_manager',
        'icon_fetcher',
        'ui.main_window',
        'ui.add_dialog',
        'ui.settings_dialog',
        'utils.file_utils',
        'utils.web_utils',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# 创建文件夹版本的可执行文件
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='QuickLauncher',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # 不显示控制台窗口
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=ICON_PATH,  # 设置可执行文件图标
)

# 打包选项说明：
# 1. console=False - 不显示控制台窗口，创建真正的GUI应用
# 2. upx=True - 使用UPX压缩可执行文件，减小体积
# 3. hiddenimports - 显式指定需要的模块，避免运行时找不到模块
# 4. excludes - 排除不需要的大型库，减小打包体积
# 5. datas - 包含配置文件和资源文件

# 注意事项：
# 1. 如需自定义图标，请将icon参数取消注释并提供.ico文件路径
# 2. 如有额外资源文件需要打包，请添加到datas列表
# 3. 如果遇到打包错误，请检查hiddenimports列表是否包含所有必要的模块