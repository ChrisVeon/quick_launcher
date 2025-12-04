# quick_launcher/config.py
import json
import os
from pathlib import Path
import uuid
from datetime import datetime
import threading
import logging
import sys

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 获取应用程序所在目录（适用于PyInstaller打包后的环境）
def get_app_dir():
    if hasattr(sys, '_MEIPASS'):
        # PyInstaller打包后，使用可执行文件所在的目录（持久化存储）
        # sys.executable指向实际的可执行文件
        exe_dir = os.path.dirname(sys.executable)
        return Path(exe_dir)
    else:
        # 开发环境下的当前目录
        return Path(os.path.dirname(os.path.abspath(__file__)))

APP_NAME = "QuickLauncher"
# 使用相对于可执行文件的路径
APP_DIR = get_app_dir()
CONFIG_DIR = APP_DIR / "config"
CONFIG_FILE_PATH = CONFIG_DIR / "config.json"
CACHE_DIR = CONFIG_DIR / "cache"

# 创建一个锁对象确保线程安全
config_lock = threading.RLock()  # 使用RLock允许同一线程重复获取锁

# 确保配置目录和缓存目录存在
def ensure_directories():
    """确保所有必要的目录存在"""
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        logger.info(f"目录检查完成: {CONFIG_DIR}, {CACHE_DIR}")
        return True
    except Exception as e:
        logger.error(f"创建目录失败: {e}")
        return False

# 初始化目录
ensure_directories()

# 默认配置
DEFAULT_CONFIG = {
    "shortcuts": [],
    "settings": {
        "grid_columns": 4,
        "icon_size": 64
    }
}

def load_config():
    """加载配置文件，如果不存在则返回默认配置"""
    # 使用读锁保护读取操作，避免在读取时被写入操作中断
    with config_lock:
        if CONFIG_FILE_PATH.exists():
            try:
                with open(CONFIG_FILE_PATH, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    # 验证配置结构是否完整
                    if validate_config_structure(config):
                        logger.info(f"成功加载配置文件: {CONFIG_FILE_PATH}")
                        return config
                    else:
                        logger.error("配置文件结构不完整，使用默认配置")
                        return DEFAULT_CONFIG.copy()
            except json.JSONDecodeError as e:
                logger.error(f"配置文件解析错误: {e}")
                return DEFAULT_CONFIG.copy()
            except FileNotFoundError:
                logger.warning(f"配置文件不存在: {CONFIG_FILE_PATH}")
                return DEFAULT_CONFIG.copy()
            except Exception as e:
                logger.error(f"读取配置文件失败: {e}")
                return DEFAULT_CONFIG.copy()
        else:
            logger.info(f"配置文件不存在，创建默认配置: {CONFIG_FILE_PATH}")
            save_config(DEFAULT_CONFIG)
            return DEFAULT_CONFIG.copy()

def validate_config_structure(config):
    """验证配置文件的结构是否完整"""
    if not isinstance(config, dict):
        return False
    
    # 检查必要的键
    if 'shortcuts' not in config or 'settings' not in config:
        return False
    
    # 检查数据类型
    if not isinstance(config['shortcuts'], list):
        return False
    
    if not isinstance(config['settings'], dict):
        return False
    
    # 确保settings中有必要的键
    if 'grid_columns' not in config['settings'] or 'icon_size' not in config['settings']:
        return False
    
    return True

def save_config(config_data):
    """保存配置文件"""
    with config_lock:
        try:
            # 确保目录存在
            if not ensure_directories():
                return False
                
            # 验证配置结构
            if not validate_config_structure(config_data):
                logger.error("尝试保存的配置结构不完整")
                return False
                
            # 为了防止读取时遇到写入一半的文件，可以先写入一个临时文件，然后原子性地重命名
            temp_file_path = CONFIG_FILE_PATH.with_suffix(CONFIG_FILE_PATH.suffix + '.tmp')
            with open(temp_file_path, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, ensure_ascii=False, indent=4)
            # 原子性重命名，覆盖原文件
            temp_file_path.replace(CONFIG_FILE_PATH)
            logger.info(f"配置文件已保存: {CONFIG_FILE_PATH}")
            return True
        except Exception as e:
            logger.error(f"保存配置文件失败: {e}")
            return False

def add_shortcut(shortcut_type, name, path):
    """添加一个新的快捷方式条目到配置中"""
    # 验证输入参数
    if shortcut_type not in ['web', 'program']:
        logger.error(f"无效的快捷方式类型: {shortcut_type}")
        return None
    
    if not name or not path:
        logger.error("快捷方式名称或路径不能为空")
        return None
    
    config = load_config()
    new_shortcut = {
        "id": str(uuid.uuid4()),
        "type": shortcut_type,
        "name": name,
        "path": path,
        "icon_path": "", # 初始时图标路径为空，后续由图标获取模块填充
        "custom_icon_path": "", # 自定义图标路径，用户选择的本地图标
        "created_at": datetime.now().isoformat()
    }
    config["shortcuts"].append(new_shortcut)
    if save_config(config):
        logger.info(f"已添加快捷方式: {name} ({shortcut_type})")
        return new_shortcut
    else:
        logger.error(f"添加快捷方式失败: {name}")
        return None

def update_shortcut(shortcut_id, **kwargs):
    """更新一个快捷方式的特定字段"""
    config = load_config()
    updated = False
    
    # 过滤掉无效的关键字参数
    valid_keys = ['name', 'path', 'icon_path', 'custom_icon_path']
    filtered_kwargs = {k: v for k, v in kwargs.items() if k in valid_keys}
    
    for shortcut in config["shortcuts"]:
        if shortcut["id"] == shortcut_id:
            shortcut.update(filtered_kwargs)
            updated = True
            break
    
    if updated:
        result = save_config(config)
        if result:
            logger.info(f"已更新快捷方式: {shortcut_id}, 更新字段: {list(filtered_kwargs.keys())}")
        return result
    else:
        logger.warning(f"未找到要更新的快捷方式: {shortcut_id}")
        return False

def remove_shortcut(shortcut_id):
    """从配置中移除一个快捷方式"""
    config = load_config()
    original_count = len(config["shortcuts"])
    config["shortcuts"] = [s for s in config["shortcuts"] if s["id"] != shortcut_id]
    
    if len(config["shortcuts"]) != original_count:
        result = save_config(config)
        if result:
            logger.info(f"已移除快捷方式: {shortcut_id}")
        return result
    else:
        logger.warning(f"未找到要移除的快捷方式: {shortcut_id}")
        return False

def get_shortcut_by_id(shortcut_id):
    """通过ID获取特定的快捷方式"""
    config = load_config()
    for shortcut in config["shortcuts"]:
        if shortcut["id"] == shortcut_id:
            return shortcut
    return None

def get_shortcuts():
    """获取所有快捷方式列表"""
    config = load_config()
    return config.get("shortcuts", [])

def get_settings():
    """获取设置"""
    config = load_config()
    return config.get("settings", DEFAULT_CONFIG["settings"])

def update_settings(**kwargs):
    """更新设置"""
    # 过滤并验证设置
    valid_settings = {}
    if 'grid_columns' in kwargs:
        # 确保网格列数在合理范围内
        grid_cols = kwargs['grid_columns']
        if isinstance(grid_cols, int) and 2 <= grid_cols <= 10:
            valid_settings['grid_columns'] = grid_cols
    
    if 'icon_size' in kwargs:
        # 确保图标大小在合理范围内
        icon_size = kwargs['icon_size']
        if isinstance(icon_size, int) and 32 <= icon_size <= 128:
            valid_settings['icon_size'] = icon_size
    
    if not valid_settings:
        logger.warning("没有有效的设置需要更新")
        return False
    
    config = load_config()
    config["settings"].update(valid_settings)
    result = save_config(config)
    if result:
        logger.info(f"设置已更新: {list(valid_settings.keys())}")
    return result

def clear_cache():
    """清理缓存目录中的过期文件"""
    try:
        if CACHE_DIR.exists():
            file_count = 0
            for file_path in CACHE_DIR.iterdir():
                if file_path.is_file():
                    file_path.unlink()
                    file_count += 1
            logger.info(f"已清理缓存目录，删除了 {file_count} 个文件")
            return True
    except Exception as e:
        logger.error(f"清理缓存失败: {e}")
        return False
    return False

# 用于测试配置模块
if __name__ == "__main__":
    print(f"App Data Directory: {CONFIG_DIR}")
    print(f"Config File Path: {CONFIG_FILE_PATH}")
    print(f"Cache Directory: {CACHE_DIR}")
    print("Default Config:", DEFAULT_CONFIG)
    print("Current Config:", load_config())
    
    # 测试添加快捷方式
    # new_shortcut = add_shortcut('web', '测试网站', 'https://example.com')
    # print(f"New shortcut added: {new_shortcut}")
    
    # 测试更新设置
    # update_settings(grid_columns=5, icon_size=80)
    # print(f"Updated settings: {get_settings()}")