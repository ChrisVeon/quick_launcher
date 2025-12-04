# quick_launcher/utils/file_utils.py
import os
import shutil
import logging
from pathlib import Path
import hashlib
from typing import Optional, Dict, Any
from datetime import datetime

# 配置日志
logger = logging.getLogger(__name__)

# 文件类型图标映射
FILE_TYPE_ICONS = {
    '.exe': 'application',
    '.dll': 'system',
    '.py': 'python',
    '.js': 'javascript',
    '.html': 'web',
    '.css': 'style',
    '.txt': 'text',
    '.doc': 'document',
    '.docx': 'document',
    '.pdf': 'pdf',
    '.jpg': 'image',
    '.jpeg': 'image',
    '.png': 'image',
    '.gif': 'image',
    '.mp3': 'audio',
    '.mp4': 'video',
    '.zip': 'archive',
    '.rar': 'archive',
    '.7z': 'archive',
}

def get_file_icon_path(file_path: str) -> Optional[str]:
    """
    获取本地文件的图标路径或图标标识符。
    
    Args:
        file_path: 文件路径
        
    Returns:
        可以是文件路径或类型标识符，UI层可以据此加载相应图标
    """
    try:
        # 参数验证
        if not file_path:
            logger.warning("Empty file path provided to get_file_icon_path")
            return None
        
        if not os.path.isfile(file_path):
            logger.warning(f"File not found: {file_path}")
            return None
        
        # 获取文件扩展名
        file_ext = Path(file_path).suffix.lower()
        
        # 返回文件类型标识符，UI层可以根据这个标识符加载相应的默认图标
        # 实际应用中，UI层会使用QFileIconProvider获取系统原生图标
        return FILE_TYPE_ICONS.get(file_ext, 'default')
        
    except Exception as e:
        logger.error(f"Error getting file icon path for {file_path}: {e}")
        return None

def validate_file_path(path: str) -> bool:
    """验证文件路径是否存在且为文件"""
    try:
        return bool(path) and os.path.isfile(path)
    except Exception as e:
        logger.error(f"Error validating file path {path}: {e}")
        return False

def get_file_info(file_path: str) -> Optional[Dict[str, Any]]:
    """
    获取文件的详细信息
    
    Args:
        file_path: 文件路径
        
    Returns:
        包含文件信息的字典，失败返回None
    """
    try:
        if not validate_file_path(file_path):
            logger.warning(f"Invalid file path: {file_path}")
            return None
        
        # 获取文件统计信息
        stat_info = os.stat(file_path)
        path_obj = Path(file_path)
        
        return {
            'name': path_obj.name,
            'stem': path_obj.stem,
            'extension': path_obj.suffix.lower(),
            'size': stat_info.st_size,
            'size_readable': get_readable_file_size(stat_info.st_size),
            'created_time': datetime.fromtimestamp(stat_info.st_ctime).isoformat(),
            'modified_time': datetime.fromtimestamp(stat_info.st_mtime).isoformat(),
            'accessed_time': datetime.fromtimestamp(stat_info.st_atime).isoformat(),
            'is_executable': os.access(file_path, os.X_OK),
            'file_type': FILE_TYPE_ICONS.get(path_obj.suffix.lower(), 'unknown')
        }
        
    except Exception as e:
        logger.error(f"Error getting file info for {file_path}: {e}")
        return None

def get_readable_file_size(size_bytes: int) -> str:
    """
    将字节大小转换为人类可读的格式
    
    Args:
        size_bytes: 字节大小
        
    Returns:
        人类可读的文件大小字符串
    """
    try:
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} PB"
    except Exception as e:
        logger.error(f"Error formatting file size {size_bytes}: {e}")
        return f"{size_bytes} B"

def create_directory_if_not_exists(dir_path: str) -> bool:
    """
    创建目录（如果不存在）
    
    Args:
        dir_path: 目录路径
        
    Returns:
        是否成功创建或目录已存在
    """
    try:
        if not dir_path:
            logger.warning("Empty directory path provided")
            return False
        
        Path(dir_path).mkdir(parents=True, exist_ok=True)
        return True
    except Exception as e:
        logger.error(f"Error creating directory {dir_path}: {e}")
        return False

def delete_file_safely(file_path: str) -> bool:
    """
    安全删除文件
    
    Args:
        file_path: 文件路径
        
    Returns:
        是否删除成功
    """
    try:
        if not file_path or not os.path.isfile(file_path):
            logger.warning(f"File not found for deletion: {file_path}")
            return False
        
        os.remove(file_path)
        logger.info(f"Successfully deleted file: {file_path}")
        return True
    except Exception as e:
        logger.error(f"Error deleting file {file_path}: {e}")
        return False

def copy_file(source: str, destination: str) -> bool:
    """
    复制文件
    
    Args:
        source: 源文件路径
        destination: 目标文件路径
        
    Returns:
        是否复制成功
    """
    try:
        if not validate_file_path(source):
            logger.warning(f"Source file not found: {source}")
            return False
        
        # 确保目标目录存在
        dest_dir = os.path.dirname(destination)
        if dest_dir and not os.path.exists(dest_dir):
            create_directory_if_not_exists(dest_dir)
        
        shutil.copy2(source, destination)
        logger.info(f"Successfully copied file from {source} to {destination}")
        return True
    except Exception as e:
        logger.error(f"Error copying file from {source} to {destination}: {e}")
        return False

def get_file_hash(file_path: str, hash_type: str = 'md5') -> Optional[str]:
    """
    计算文件的哈希值
    
    Args:
        file_path: 文件路径
        hash_type: 哈希算法类型 ('md5', 'sha1', 'sha256')
        
    Returns:
        文件哈希值，失败返回None
    """
    try:
        if not validate_file_path(file_path):
            logger.warning(f"Invalid file path for hashing: {file_path}")
            return None
        
        # 选择哈希算法
        if hash_type == 'md5':
            hash_obj = hashlib.md5()
        elif hash_type == 'sha1':
            hash_obj = hashlib.sha1()
        elif hash_type == 'sha256':
            hash_obj = hashlib.sha256()
        else:
            logger.error(f"Unsupported hash type: {hash_type}")
            return None
        
        # 分块读取文件并计算哈希
        chunk_size = 8192
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(chunk_size), b''):
                hash_obj.update(chunk)
        
        return hash_obj.hexdigest()
        
    except Exception as e:
        logger.error(f"Error calculating hash for {file_path}: {e}")
        return None

def get_executable_path(file_path: str) -> Optional[str]:
    """
    获取可执行文件的完整路径（处理不同操作系统的情况）
    
    Args:
        file_path: 可能是相对路径或程序名
        
    Returns:
        完整的可执行文件路径，失败返回None
    """
    try:
        # 如果是绝对路径且存在，直接返回
        if os.path.isabs(file_path) and validate_file_path(file_path):
            return file_path
        
        # 在Windows上，检查.exe扩展名
        if os.name == 'nt':
            # 如果没有.exe扩展名，尝试添加
            if not file_path.endswith('.exe'):
                test_path = file_path + '.exe'
                if validate_file_path(test_path):
                    return os.path.abspath(test_path)
        
        # 检查PATH环境变量中的程序
        for path in os.environ.get('PATH', '').split(os.pathsep):
            test_path = os.path.join(path, file_path)
            if validate_file_path(test_path):
                return os.path.abspath(test_path)
            
            # 在Windows上，再检查一次带.exe扩展名的版本
            if os.name == 'nt' and not file_path.endswith('.exe'):
                test_path = test_path + '.exe'
                if validate_file_path(test_path):
                    return os.path.abspath(test_path)
        
        logger.warning(f"Executable not found: {file_path}")
        return None
        
    except Exception as e:
        logger.error(f"Error resolving executable path for {file_path}: {e}")
        return None


def load_icon_from_paths(icon_paths: Dict[str, str], priority_order: Optional[list] = None) -> Optional[object]:
    """
    从多个路径中加载图标，按优先级顺序尝试
    
    Args:
        icon_paths: 图标路径字典，键为图标类型，值为路径
        priority_order: 图标类型的优先级顺序列表
        
    Returns:
        加载成功的QIcon对象，如果所有路径都失败则返回None
    """
    try:
        from PyQt6.QtGui import QIcon
        
        if priority_order is None:
            priority_order = ['ico', 'png', 'simple_ico']
        
        for icon_type in priority_order:
            if icon_type in icon_paths:
                icon_path = icon_paths[icon_type]
                logger.info(f"尝试加载图标类型 {icon_type} 从 {icon_path}")
                
                if os.path.exists(icon_path):
                    try:
                        icon = QIcon(icon_path)
                        # 验证图标是否有效
                        if not icon.isNull() and icon.availableSizes():
                            logger.info(f"成功从 {icon_path} 加载图标 ({icon_type} 格式)")
                            return icon
                        else:
                            logger.warning(f"图标文件存在但无效或无可用尺寸: {icon_path}")
                    except Exception as e:
                        logger.error(f"加载图标失败: {e}")
                else:
                    logger.warning(f"图标文件不存在: {icon_path}")
        
        logger.warning("所有图标文件都无法加载")
        return None
    except Exception as e:
        logger.error(f"加载图标时发生错误: {e}")
        return None


def create_default_icon(size: int = 32, color: tuple = (0, 120, 215)) -> object:
    """
    创建默认图标
    
    Args:
        size: 图标大小
        color: 图标颜色（RGB）
        
    Returns:
        创建的QIcon对象
    """
    try:
        from PyQt6.QtGui import QPixmap, QColor, QIcon
        
        pixmap = QPixmap(size, size)
        pixmap.fill(QColor(*color))
        return QIcon(pixmap)
    except Exception as e:
        logger.error(f"创建默认图标失败: {e}")
        from PyQt6.QtGui import QIcon
        return QIcon()
