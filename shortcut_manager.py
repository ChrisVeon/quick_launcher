# quick_launcher/shortcut_manager.py
import logging
import os
from PyQt6.QtCore import QFileInfo
from PyQt6.QtWidgets import QFileIconProvider
from config import add_shortcut, remove_shortcut, get_shortcuts, update_shortcut, get_settings, update_settings
from icon_fetcher import icon_fetcher_instance # 异步图标获取实例

# 配置日志
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

class ShortcutManager:
    def __init__(self):
        try:
            self.shortcuts = get_shortcuts()
            self.settings = get_settings()
            self._icon_cache = {}  # 内存图标缓存
            logger.info(f"ShortcutManager initialized with {len(self.shortcuts)} shortcuts")
        except Exception as e:
            logger.error(f"Failed to initialize ShortcutManager: {e}")
            self.shortcuts = []
            self.settings = {}
            self._icon_cache = {}

    def add_shortcut(self, shortcut_type, name, path):
        """添加快捷方式，返回新创建的快捷方式数据"""
        try:
            # 参数验证
            if shortcut_type not in ['web', 'program']:
                logger.error(f"Invalid shortcut type: {shortcut_type}")
                raise ValueError(f"Invalid shortcut type: {shortcut_type}")
            
            if not name or not isinstance(name, str):
                logger.error("Shortcut name must be a non-empty string")
                raise ValueError("Shortcut name must be a non-empty string")
            
            if not path or not isinstance(path, str):
                logger.error("Shortcut path must be a non-empty string")
                raise ValueError("Shortcut path must be a non-empty string")
            
            new_shortcut = add_shortcut(shortcut_type, name, path)
            self.shortcuts.append(new_shortcut)
            logger.info(f"Shortcut added: {new_shortcut['id']} - {name}")
            return new_shortcut
        except Exception as e:
            logger.error(f"Failed to add shortcut: {e}")
            raise

    def remove_shortcut(self, shortcut_id):
        """移除快捷方式"""
        try:
            if not shortcut_id or not isinstance(shortcut_id, str):
                logger.error("Invalid shortcut_id")
                raise ValueError("Invalid shortcut_id")
                
            remove_shortcut(shortcut_id)
            self.shortcuts = [s for s in self.shortcuts if s["id"] != shortcut_id]
            
            # 清理图标缓存
            if shortcut_id in self._icon_cache:
                del self._icon_cache[shortcut_id]
                
            logger.info(f"Shortcut removed: {shortcut_id}")
        except Exception as e:
            logger.error(f"Failed to remove shortcut {shortcut_id}: {e}")
            raise

    def update_shortcut(self, shortcut_id, **kwargs):
        """更新快捷方式信息"""
        try:
            if not shortcut_id or not isinstance(shortcut_id, str):
                logger.error("Invalid shortcut_id")
                raise ValueError("Invalid shortcut_id")
                
            # 验证更新参数
            valid_keys = ['name', 'path', 'type', 'icon_path', 'custom_icon_path']
            for key in kwargs:
                if key not in valid_keys:
                    logger.warning(f"Unknown update key: {key}")
            
            success = update_shortcut(shortcut_id, **kwargs)
            if success:
                for shortcut in self.shortcuts:
                    if shortcut["id"] == shortcut_id:
                        shortcut.update(kwargs)
                        # 清理图标缓存，强制重新获取
                        if shortcut_id in self._icon_cache:
                            del self._icon_cache[shortcut_id]
                        break
                logger.info(f"Shortcut updated: {shortcut_id} with {kwargs}")
            else:
                logger.warning(f"Failed to update shortcut: {shortcut_id}")
                
            return success
        except Exception as e:
            logger.error(f"Error updating shortcut {shortcut_id}: {e}")
            raise

    def get_all_shortcuts(self):
        """获取所有快捷方式列表"""
        try:
            return self.shortcuts.copy()  # 返回副本以防止外部修改
        except Exception as e:
            logger.error(f"Error getting shortcuts: {e}")
            return []
            
    def update_shortcuts_order(self, new_order_shortcuts):
        """更新快捷方式的顺序
        
        Args:
            new_order_shortcuts: 重新排序后的快捷方式列表
        """
        try:
            # 验证输入列表
            if not isinstance(new_order_shortcuts, list):
                logger.error("update_shortcuts_order: new_order_shortcuts must be a list")
                return False
            
            # 确保所有快捷方式都有ID
            for shortcut in new_order_shortcuts:
                if 'id' not in shortcut:
                    logger.error("update_shortcuts_order: shortcut missing 'id' field")
                    return False
            
            # 更新内部快捷方式列表
            self.shortcuts = new_order_shortcuts.copy()
            
            # 导入必要的配置模块函数
            from .config import save_shortcuts
            # 保存更新后的快捷方式到配置
            save_shortcuts(self.shortcuts)
            
            logger.info("Shortcuts order updated successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error updating shortcuts order: {e}")
            return False
            
    def get_shortcut_by_id(self, shortcut_id):
        """通过ID获取特定快捷方式"""
        try:
            for shortcut in self.shortcuts:
                if shortcut["id"] == shortcut_id:
                    return shortcut.copy()  # 返回副本
            logger.warning(f"Shortcut not found: {shortcut_id}")
            return None
        except Exception as e:
            logger.error(f"Error getting shortcut {shortcut_id}: {e}")
            return None

    def get_settings(self):
        """获取当前设置"""
        try:
            return self.settings.copy()  # 返回副本以防止外部修改
        except Exception as e:
            logger.error(f"Error getting settings: {e}")
            return {}

    def update_settings(self, **kwargs):
        """更新设置"""
        try:
            # 验证设置参数
            valid_settings = ['grid_columns', 'icon_size']
            for key, value in kwargs.items():
                if key not in valid_settings:
                    logger.warning(f"Unknown setting: {key}")
                # 验证值范围
                if key == 'grid_columns' and (value < 1 or value > 8):
                    logger.error(f"Invalid grid_columns value: {value}")
                    raise ValueError("Grid columns must be between 1 and 8")
                if key == 'icon_size' and (value < 32 or value > 128):
                    logger.error(f"Invalid icon_size value: {value}")
                    raise ValueError("Icon size must be between 32 and 128")
            
            update_settings(**kwargs)
            self.settings.update(kwargs)
            logger.info(f"Settings updated: {kwargs}")
            # UI需要根据新设置重新布局
            return True
        except Exception as e:
            logger.error(f"Failed to update settings: {e}")
            raise

    def refresh_shortcuts(self):
        """刷新快捷方式列表（例如从配置文件重新加载）"""
        try:
            old_count = len(self.shortcuts)
            self.shortcuts = get_shortcuts()
            new_count = len(self.shortcuts)
            
            # 清理不再存在的快捷方式的图标缓存
            current_ids = {s["id"] for s in self.shortcuts}
            cache_ids_to_remove = [sid for sid in self._icon_cache if sid not in current_ids]
            for sid in cache_ids_to_remove:
                del self._icon_cache[sid]
            
            logger.info(f"Shortcuts refreshed: {old_count} -> {new_count}")
            return self.shortcuts.copy()
        except Exception as e:
            logger.error(f"Failed to refresh shortcuts: {e}")
            return []

    async def fetch_icon_for_shortcut(self, shortcut_data):
        """异步为指定快捷方式获取图标"""
        try:
            # 参数验证
            required_fields = ['id', 'type', 'path']
            for field in required_fields:
                if field not in shortcut_data:
                    logger.error(f"Missing required field in shortcut_data: {field}")
                    raise ValueError(f"Missing required field: {field}")
            
            shortcut_id = shortcut_data['id']
            shortcut_type = shortcut_data['type']
            path_or_url = shortcut_data['path']
            
            # 检查内存缓存
            if shortcut_id in self._icon_cache:
                logger.debug(f"Using cached icon for: {shortcut_id}")
                return self._icon_cache[shortcut_id]
            
            # 检查是否存在自定义图标
            from PyQt6.QtGui import QPixmap, QImage, QIcon
            custom_icon_path = shortcut_data.get('custom_icon_path', '')
            if custom_icon_path and os.path.exists(custom_icon_path):
                logger.info(f"Using custom icon for: {shortcut_id} - {custom_icon_path}")
                pixmap = QPixmap(custom_icon_path)
                if not pixmap.isNull():
                    # 缓存到内存中
                    self._icon_cache[shortcut_id] = pixmap
                    logger.info(f"Custom icon loaded successfully for: {shortcut_id}")
                    return pixmap
                else:
                    logger.warning(f"Failed to load custom icon: {custom_icon_path}")
            
            # 调用异步的 icon_fetcher
            if shortcut_type == "program":
                # 对于程序类型，确保获取目标文件的原生图标（而非快捷方式本身的图标）
                from PyQt6.QtCore import QFileInfo
                
                # 确保文件路径存在且有效
                if not os.path.exists(path_or_url):
                    logger.warning(f"Program path does not exist: {path_or_url}")
                    # 返回默认图标
                    return await icon_fetcher_instance.get_icon_pixmap(shortcut_type, path_or_url, shortcut_id, None)
                
                try:
                    # 使用QFileIconProvider从目标路径获取原生图标
                    logger.info(f"Fetching native icon from target path: {path_or_url}")
                    icon_provider = QFileIconProvider()
                    file_icon = icon_provider.icon(QFileInfo(path_or_url))
                    file_pixmap = file_icon.pixmap(128, 128)
                    
                    if file_pixmap.isNull():
                        logger.warning(f"Failed to get native icon from target path: {path_or_url}")
                        file_pixmap = None
                    else:
                        logger.info(f"Successfully fetched native icon from target path: {path_or_url}")
                except Exception as e:
                    logger.error(f"Error getting program icon from target path: {e}")
                    file_pixmap = None
                
                # 确保使用目标路径进行图标获取
                # 获取快捷方式名称，用于图标缓存命名
                shortcut_name = shortcut_data.get('name', '')
                pixmap = await icon_fetcher_instance.get_icon_pixmap(shortcut_type, path_or_url, shortcut_id, file_pixmap, name=shortcut_name)
            else:
                # 对于网页类型，不需要pixmap_for_program参数
                # 获取快捷方式名称，用于图标缓存命名
                shortcut_name = shortcut_data.get('name', '')
                pixmap = await icon_fetcher_instance.get_icon_pixmap(shortcut_type, path_or_url, shortcut_id, name=shortcut_name)
            
            if pixmap:
                # 缓存到内存中
                self._icon_cache[shortcut_id] = pixmap
                logger.info(f"Icon fetched successfully for: {shortcut_id}")
                # icon_fetcher 已经在获取图标后更新了配置
                return pixmap
            else:
                logger.warning(f"Failed to fetch icon for: {shortcut_id}")
                return None
                
        except Exception as e:
            logger.error(f"Error fetching icon for shortcut: {e}")
            return None
            
    def clear_icon_cache(self):
        """清理内存中的图标缓存和磁盘缓存"""
        # 清理内存缓存
        cache_size = len(self._icon_cache)
        self._icon_cache.clear()
        logger.info(f"内存图标缓存已清理，移除 {cache_size} 个项目")
        
        # 调用icon_fetcher的clear_all_cache方法清理磁盘缓存
        try:
            from icon_fetcher import icon_fetcher_instance
            icon_fetcher_instance.clear_all_cache()
            logger.info("磁盘图标缓存已清理")
        except Exception as e:
            logger.error(f"清理磁盘图标缓存失败: {e}")
        
    def get_cache_info(self):
        """获取缓存信息"""
        return {
            'icon_cache_size': len(self._icon_cache),
            'shortcuts_count': len(self.shortcuts)
        }
    # --- 修改：在主线程中获取图标的方法 (现在是异步的) ---