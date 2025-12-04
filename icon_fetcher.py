# quick_launcher/icon_fetcher.py (增强版)
import asyncio
import aiohttp
import logging
import os
import io
from typing import Optional, Dict
from PyQt6.QtGui import QPixmap, QIcon, QImage
from PyQt6.QtCore import QBuffer, QIODevice
from PyQt6.QtCore import QFileInfo
from utils.web_utils import get_favicon_url_async
from config import CACHE_DIR, update_shortcut
from utils.file_utils import get_file_icon_path

# 配置日志记录器
logger = logging.getLogger(__name__)

# 确保缓存目录存在
os.makedirs(CACHE_DIR, exist_ok=True)

class IconFetcher:
    def __init__(self):
        # 内存缓存，减少重复加载
        self.memory_cache: Dict[str, QPixmap] = {}
        # 缓存清理阈值 (100MB)
        self.cache_size_limit = 100 * 1024 * 1024
        logger.info("图标获取器初始化完成")

    async def fetch_web_icon(self, url: str, shortcut_id: str, name: Optional[str] = None) -> Optional[QPixmap]:
        """
        异步获取网页图标并缓存。
        :param url: 网页URL
        :param shortcut_id: 快捷方式ID，用于缓存文件命名
        :param name: 程序名称，如果提供则使用它命名缓存文件
        :return: 图标QPixmap对象，如果获取失败则返回None
        """
        # 参数验证
        if not url or not shortcut_id:
            logger.warning("URL或shortcut_id为空，无法获取网页图标")
            return None
        
        # 检查内存缓存
        cache_key = f"web_{shortcut_id}"
        if cache_key in self.memory_cache:
            logger.debug(f"从内存缓存返回网页图标: {shortcut_id}")
            return self.memory_cache[cache_key]
        
        try:
            # 首先检查是否已有缓存文件
            cached_files = [f for f in os.listdir(CACHE_DIR) if f.startswith(f"{shortcut_id}")]
            for cached_file in cached_files:
                cache_path = os.path.join(CACHE_DIR, cached_file)
                pixmap = QPixmap(cache_path)
                if not pixmap.isNull():
                    logger.debug(f"从已存在的缓存文件加载图标: {cache_path}")
                    self.memory_cache[cache_key] = pixmap
                    return pixmap
            
            # 获取favicon URL
            async with aiohttp.ClientSession() as session:
                favicon_url = await get_favicon_url_async(session, url)
                
                if favicon_url:
                    local_path = await self.download_favicon_async(favicon_url, shortcut_id)
                    if local_path:
                        pixmap = QPixmap(local_path)
                        if not pixmap.isNull():
                            # 调整图标大小以优化内存使用
                            pixmap = self._resize_icon(pixmap)
                            # 更新配置
                            try:
                                update_shortcut(shortcut_id, icon_path=local_path)
                                logger.info(f"图标路径已更新到配置中: {shortcut_id}")
                            except Exception as e:
                                logger.error(f"更新图标配置失败: {e}")
                            # 添加到内存缓存
                            self.memory_cache[cache_key] = pixmap
                            return pixmap
                        else:
                            logger.error(f"无法从缓存文件加载QPixmap: {local_path}")
                            # 清理无效的缓存文件
                            try:
                                if os.path.exists(local_path):
                                    os.remove(local_path)
                            except Exception as e:
                                logger.warning(f"清理无效缓存文件失败: {e}")
                    else:
                        logger.warning(f"无法从 {favicon_url} 下载favicon")
                else:
                    logger.info(f"未找到URL的favicon: {url}")
        except Exception as e:
            logger.error(f"获取网页图标时发生错误: {e}", exc_info=True)
        
        # 尝试返回默认图标
        return self._get_default_icon()

    async def download_favicon_async(self, favicon_url: str, shortcut_id: str) -> Optional[str]:
        """
        异步下载favicon并保存到本地缓存。
        """
        try:
            # 检查缓存大小并在需要时清理
            self._clean_cache_if_needed()
            
            async with aiohttp.ClientSession() as session:
                async with session.get(favicon_url, timeout=10, allow_redirects=True) as response:
                    response.raise_for_status()
                    content_type = response.headers.get('content-type', '')
                    if not content_type.startswith('image/'):
                        logger.warning(f"下载的内容不是图片: {content_type}")
                        return None

                    # 确定文件扩展名
                    from urllib.parse import urlparse
                    parsed_url = urlparse(favicon_url)
                    ext = os.path.splitext(parsed_url.path)[1]
                    if not ext or ext not in ['.ico', '.png', '.jpg', '.jpeg', '.gif', '.svg']:
                         if 'png' in content_type:
                             ext = '.png'
                         elif 'jpeg' in content_type or 'jpg' in content_type:
                             ext = '.jpg'
                         elif 'gif' in content_type:
                             ext = '.gif'
                         elif 'svg' in content_type:
                             ext = '.svg'
                         else:
                             ext = '.ico'

                    # 直接使用shortcut_id作为文件名基础
                    filename_base = shortcut_id
                    # 确保文件名合法，移除或替换非法字符
                    filename_base = "".join(c for c in filename_base if c.isalnum() or c in ('_', '-', ' ')).strip()
                    if not filename_base:
                        filename_base = shortcut_id
                        
                    cache_filename = f"{filename_base}{ext}"
                    cache_path = os.path.join(CACHE_DIR, cache_filename)
                    temp_path = f"{cache_path}.tmp"

                    try:
                        # 使用aiofiles进行异步文件写入
                        import aiofiles
                        async with aiofiles.open(temp_path, 'wb') as f:
                            async for chunk in response.content.iter_chunked(8192):
                                await f.write(chunk)
                        
                        # 原子性地重命名临时文件，确保文件完整性
                        os.replace(temp_path, cache_path)
                        
                        logger.info(f"Favicon已下载并缓存: {cache_path}")
                        return str(cache_path)
                    except ImportError:
                        # 如果没有aiofiles，使用同步写入作为后备
                        logger.warning("aiofiles未安装，使用同步文件写入")
                        data = await response.read()
                        with open(temp_path, 'wb') as f:
                            f.write(data)
                        os.replace(temp_path, cache_path)
                        return str(cache_path)

        except aiohttp.ClientError as e:
            logger.error(f"从 {favicon_url} 下载favicon失败: {e}")
        except Exception as e:
            logger.error(f"保存favicon到缓存失败: {e}", exc_info=True)
        
        return None

    # --- 增强：fetch_program_icon 功能更完善 ---
    async def fetch_program_icon(self, pixmap_to_cache: QPixmap, shortcut_id: str, name: Optional[str] = None) -> Optional[QPixmap]:
        """
        将给定的 QPixmap 缓存到本地文件。
        :param pixmap_to_cache: 要缓存的 QPixmap 对象 (必须在主线程中生成)
        :param shortcut_id: 快捷方式ID，用于缓存文件命名
        :param name: 程序名称，如果提供则使用它命名缓存文件
        :return: 缓存后的 QPixmap 对象，如果缓存失败则返回原对象
        """
        # 参数验证
        if not shortcut_id:
            logger.warning("shortcut_id为空，无法缓存程序图标")
            return pixmap_to_cache
        
        # 检查内存缓存
        cache_key = f"program_{shortcut_id}"
        if cache_key in self.memory_cache:
            logger.debug(f"从内存缓存返回程序图标: {shortcut_id}")
            return self.memory_cache[cache_key]
        
        if not pixmap_to_cache or pixmap_to_cache.isNull():
            logger.warning("无效的QPixmap对象，无法缓存")
            return self._get_default_icon()
        
        try:
            # 检查缓存大小并在需要时清理
            self._clean_cache_if_needed()
            
            # 调整图标大小
            resized_pixmap = self._resize_icon(pixmap_to_cache)
            
            # 使用程序名称命名缓存文件，如果没有名称则回退到shortcut_id
            filename_base = name if name else shortcut_id
            # 确保文件名合法，移除或替换非法字符
            filename_base = "".join(c for c in filename_base if c.isalnum() or c in ('_', '-', ' ')).strip()
            if not filename_base:
                filename_base = shortcut_id
                
            cache_filename = f"{filename_base}_program.png"
            cache_path = os.path.join(CACHE_DIR, cache_filename)
            temp_path = f"{cache_path}.tmp"

            qimage = resized_pixmap.toImage()
            if qimage.isNull():
                logger.error(f"无法将QPixmap转换为QImage进行缓存")
                return resized_pixmap

            try:
                # 将 QImage 保存为 PNG 格式的字节，使用PyQt6的QBuffer
                buffer = QBuffer()
                buffer.open(QIODevice.OpenModeFlag.WriteOnly)
                qimage.save(buffer, "PNG")
                image_bytes = buffer.data()
                buffer.close()

                # 尝试使用aiofiles进行异步写入
                try:
                    import aiofiles
                    async with aiofiles.open(temp_path, 'wb') as f:
                        await f.write(image_bytes)
                except ImportError:
                    # 如果没有aiofiles，使用同步写入
                    logger.warning("aiofiles未安装，使用同步文件写入")
                    with open(temp_path, 'wb') as f:
                        f.write(image_bytes)
                
                # 原子性地重命名临时文件
                os.replace(temp_path, cache_path)

                if os.path.exists(cache_path):
                    # 更新配置
                    try:
                        update_shortcut(shortcut_id, icon_path=str(cache_path))
                        logger.info(f"程序图标已缓存并更新配置: {shortcut_id}")
                    except Exception as e:
                        logger.error(f"更新图标配置失败: {e}")
                    
                    # 添加到内存缓存
                    self.memory_cache[cache_key] = resized_pixmap
                    return resized_pixmap
                else:
                    logger.error(f"无法保存程序图标到缓存: {cache_path}")
            except Exception as e:
                logger.error(f"保存程序图标到缓存时发生错误: {e}", exc_info=True)
        except Exception as e:
            logger.error(f"处理程序图标时发生错误: {e}", exc_info=True)

        return resized_pixmap  # 返回调整大小后的图标，即使缓存失败

    async def get_icon_pixmap(self, item_type: str, path_or_url: str, 
                             shortcut_id: Optional[str] = None, 
                             pixmap_for_program: Optional[QPixmap] = None,
                             name: Optional[str] = None) -> Optional[QPixmap]:
        """
        统一的异步图标获取接口。
        :param item_type: 'web' 或 'program'
        :param path_or_url: URL或程序路径
        :param shortcut_id: 仅在web类型时需要，用于缓存
        :param pixmap_for_program: 仅在program类型时需要，已提取的QPixmap
        :param name: 程序名称，用于缓存文件命名
        :return: 图标QPixmap对象
        """
        try:
            if item_type == "web":
                if shortcut_id is None:
                    logger.error("获取网页图标时缺少shortcut_id参数")
                    raise ValueError("shortcut_id is required for web icons.")
                return await self.fetch_web_icon(path_or_url, shortcut_id, name)
            elif item_type == "program":
                if pixmap_for_program is not None:
                    return await self.fetch_program_icon(pixmap_for_program, shortcut_id, name)
                else:
                    logger.error("获取程序图标时缺少pixmap_for_program参数")
                    return self._get_default_icon()
            else:
                logger.error(f"未知的图标类型: {item_type}")
                raise ValueError(f"Unknown item type: {item_type}")
        except Exception as e:
            logger.error(f"获取图标pixmap时发生错误: {e}", exc_info=True)
            return self._get_default_icon()
    
    def _resize_icon(self, pixmap: QPixmap, max_size: int = 128) -> QPixmap:
        """
        调整图标大小以优化内存使用
        """
        if not pixmap or pixmap.isNull():
            return pixmap
        
        try:
            if pixmap.width() > max_size or pixmap.height() > max_size:
                # 使用KeepAspectRatio保持宽高比
                from PyQt6.QtCore import Qt
                return pixmap.scaled(max_size, max_size, aspectRatioMode=Qt.AspectRatioMode.KeepAspectRatio)
            return pixmap
        except Exception as e:
            logger.warning(f"调整图标大小时发生错误: {e}")
            return pixmap
    
    def _get_default_icon(self) -> Optional[QPixmap]:
        """
        获取默认图标
        """
        try:
            # 尝试从resources目录加载默认图标
            default_icon_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                "resources", "default_icon.png"
            )
            
            if os.path.exists(default_icon_path):
                pixmap = QPixmap(default_icon_path)
                if not pixmap.isNull():
                    return self._resize_icon(pixmap)
            
            # 如果没有找到默认图标，创建一个简单的占位图标
            pixmap = QPixmap(64, 64)
            pixmap.fill()  # 默认填充白色
            return pixmap
        except Exception as e:
            logger.error(f"获取默认图标失败: {e}")
            return None
    
    def _get_cache_size(self) -> int:
        """
        获取缓存目录的总大小（字节）
        """
        total_size = 0
        try:
            for dirpath, dirnames, filenames in os.walk(CACHE_DIR):
                for filename in filenames:
                    filepath = os.path.join(dirpath, filename)
                    if os.path.exists(filepath):
                        try:
                            total_size += os.path.getsize(filepath)
                        except Exception:
                            continue
        except Exception as e:
            logger.error(f"计算缓存大小失败: {e}")
        return total_size
    
    def _clean_cache_if_needed(self) -> int:
        """
        当缓存超过阈值时清理缓存
        返回删除的文件数量
        """
        try:
            current_size = self._get_cache_size()
            if current_size <= self.cache_size_limit:
                return 0
            
            logger.info(f"缓存大小超过限制: {current_size/1024/1024:.2f}MB > {self.cache_size_limit/1024/1024:.2f}MB，开始清理")
            
            # 获取所有缓存文件及其元数据
            cache_files = []
            for dirpath, dirnames, filenames in os.walk(CACHE_DIR):
                for filename in filenames:
                    filepath = os.path.join(dirpath, filename)
                    if os.path.exists(filepath):
                        try:
                            mtime = os.path.getmtime(filepath)  # 修改时间
                            atime = os.path.getatime(filepath)  # 访问时间
                            size = os.path.getsize(filepath)
                            # 使用访问时间作为主要排序依据，修改时间作为次要依据
                            cache_files.append((filepath, atime, mtime, size))
                        except Exception:
                            continue
            
            # 按访问时间排序，保留最近访问的文件
            cache_files.sort(key=lambda x: (x[1], x[2]), reverse=True)
            
            # 删除最久未访问的文件，直到缓存大小合适
            current_size = 0
            files_to_keep = []
            
            for filepath, atime, mtime, size in cache_files:
                if current_size + size <= self.cache_size_limit:
                    files_to_keep.append(filepath)
                    current_size += size
            
            # 删除不需要保留的文件
            deleted_count = 0
            for filepath, _, _, _ in cache_files:
                if filepath not in files_to_keep:
                    try:
                        os.remove(filepath)
                        deleted_count += 1
                        # 同时从内存缓存中移除相关条目
                        for key in list(self.memory_cache.keys()):
                            if os.path.basename(filepath).startswith(key.split('_')[-1]):
                                del self.memory_cache[key]
                    except Exception as e:
                        logger.error(f"删除缓存文件失败 {filepath}: {e}")
            
            logger.info(f"缓存清理完成，删除了 {deleted_count} 个文件")
            return deleted_count
        except Exception as e:
            logger.error(f"清理缓存时发生错误: {e}")
            return 0
    
    def clear_all_cache(self) -> bool:
        """
        清理所有缓存（内存和磁盘）
        
        Returns:
            是否清理成功
        """
        try:
            # 清除内存缓存
            self.clear_memory_cache()
            
            # 清除磁盘缓存
            deleted_count = 0
            for dirpath, dirnames, filenames in os.walk(CACHE_DIR):
                for filename in filenames:
                    filepath = os.path.join(dirpath, filename)
                    try:
                        os.remove(filepath)
                        deleted_count += 1
                    except Exception as e:
                        logger.error(f"删除缓存文件失败 {filepath}: {e}")
            
            logger.info(f"已清理所有缓存，删除了 {deleted_count} 个文件")
            return True
        except Exception as e:
            logger.error(f"清理所有缓存时发生错误: {e}")
            return False
    
    def clear_memory_cache(self) -> None:
        """
        清除内存缓存
        """
        cache_size = len(self.memory_cache)
        self.memory_cache.clear()
        logger.info(f"内存缓存已清除，共 {cache_size} 个图标")
    
    def get_cache_statistics(self) -> Dict:
        """
        获取缓存统计信息
        """
        try:
            file_count = 0
            for _, _, filenames in os.walk(CACHE_DIR):
                file_count += len(filenames)
            
            return {
                "cache_directory": str(CACHE_DIR),
                "file_count": file_count,
                "cache_size_bytes": self._get_cache_size(),
                "cache_size_mb": self._get_cache_size() / 1024 / 1024,
                "memory_cache_size": len(self.memory_cache)
            }
        except Exception as e:
            logger.error(f"获取缓存统计信息失败: {e}")
            return {"error": str(e)}

# 全局实例，方便调用
icon_fetcher_instance = IconFetcher()