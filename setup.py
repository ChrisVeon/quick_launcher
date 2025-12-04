from setuptools import setup, find_packages
import os
import sys

# 获取项目根目录
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))

def get_version():
    """从模块中获取版本号"""
    try:
        # 如果有版本文件或模块，从那里获取
        version = "0.1.0"  # 默认版本
        return version
    except Exception:
        return "0.1.0"

def get_long_description():
    """获取项目的详细描述"""
    try:
        with open(os.path.join(ROOT_DIR, "README.md"), "r", encoding="utf-8") as f:
            return f.read()
    except Exception:
        return "快速启动器 - 一个用于管理和启动应用程序与网站快捷方式的桌面工具"

# 读取依赖项
with open(os.path.join(ROOT_DIR, "requirements.txt"), "r") as f:
    requirements = f.read().splitlines()
    # 过滤掉注释和空行
    requirements = [req for req in requirements if req and not req.strip().startswith("#")]

# 项目配置
setup(
    name="quick_launcher",
    version=get_version(),
    description="快速启动器 - 一个用于管理和启动应用程序与网站快捷方式的桌面工具",
    long_description=get_long_description(),
    long_description_content_type="text/markdown",
    author="Your Name",
    author_email="your.email@example.com",
    url="https://github.com/yourusername/quick_launcher",  # 替换为实际的GitHub或项目URL
    license="MIT",
    packages=find_packages(),
    include_package_data=True,
    package_data={
        "quick_launcher": ["*.json", "ui/*.py", "utils/*.py"],
    },
    data_files=[
        ("", ["config.json"]),
    ],
    install_requires=requirements,
    extras_require={
        "dev": [
            "black",
            "isort",
            "flake8",
            "pytest",
            "pytest-asyncio",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Desktop Environment :: Window Managers",
        "Topic :: Utilities",
    ],
    python_requires='>=3.8',
    entry_points={
        "console_scripts": [
            "quick_launcher=quick_launcher.main:main",
        ],
    },
    keywords=["quick launcher", "shortcut manager", "desktop tool", "application launcher"],
    project_urls={
        "Bug Reports": "https://github.com/yourusername/quick_launcher/issues",
        "Source": "https://github.com/yourusername/quick_launcher",
    },
    # 启用zip_safe可能会导致资源文件访问问题，特别是使用PyQt时
    zip_safe=False,
)