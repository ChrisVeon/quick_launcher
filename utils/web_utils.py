# quick_launcher/utils/web_utils.py
import asyncio
import aiohttp
import logging
import re
import os
from typing import Optional
from urllib.parse import urljoin, urlparse, quote, unquote
from bs4 import BeautifulSoup
import ssl

# 配置日志
logger = logging.getLogger(__name__)

# 常见的图标路径
COMMON_FAVICON_PATHS = [
    '/favicon.ico',
    '/apple-touch-icon.png',
    '/apple-touch-icon-precomposed.png',
    '/icon.png',
    '/logo.png',
    '/static/favicon.ico',
    '/assets/favicon.ico',
    '/favicon.png',
    '/favicon-16x16.png',
    '/favicon-32x32.png',
    '/favicon-96x96.png',
    '/favicon-194x194.png',
    '/android-chrome-192x192.png',
    '/android-chrome-512x512.png',
    '/static/icons/favicon.ico',
    '/assets/images/favicon.ico',
    '/images/favicon.ico',
    '/icons/favicon.ico'
]

# 有效的图片MIME类型
VALID_IMAGE_MIME_TYPES = {
    'image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/webp',
    'image/x-icon', 'image/vnd.microsoft.icon', 'image/svg+xml'
}

# 重定向最大次数
MAX_REDIRECTS = 5

# 默认超时设置
DEFAULT_TIMEOUT = aiohttp.ClientTimeout(
    total=10,
    connect=5,
    sock_connect=5,
    sock_read=10
)

# 创建SSL上下文
def create_ssl_context() -> Optional[ssl.SSLContext]:
    """创建安全的SSL上下文"""
    try:
        context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
        context.check_hostname = True
        context.verify_mode = ssl.CERT_REQUIRED
        return context
    except Exception as e:
        logger.error(f"Error creating SSL context: {e}")
        return None

# URL验证正则表达式
URL_PATTERN = re.compile(
    r'^https?://'  # http:// or https://
    r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
    r'localhost|'  # localhost...
    r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
    r'(?::\d+)?'  # optional port
    r'(?:/?|[/?]\S+)$', re.IGNORECASE)

def is_valid_url(url: str) -> bool:
    """
    验证URL格式是否有效
    
    Args:
        url: 要验证的URL
        
    Returns:
        URL是否有效
    """
    try:
        if not url or not isinstance(url, str):
            return False
        
        # 使用正则表达式进行基本验证
        if not URL_PATTERN.match(url):
            return False
        
        # 使用urlparse进行更深入的验证
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except Exception as e:
        logger.error(f"Error validating URL {url}: {e}")
        return False

def normalize_url(url: str) -> Optional[str]:
    """
    规范化URL，添加协议前缀等
    
    Args:
        url: 原始URL
        
    Returns:
        规范化后的URL
    """
    try:
        if not url:
            return None
        
        # 移除首尾空白字符
        url = url.strip()
        
        # 如果没有协议前缀，添加https
        if not url.startswith(('http://', 'https://')):
            # 检查是否是IP地址或域名
            if '.' in url and not url.startswith(('www.', 'ftp://', 'file://')):
                url = 'https://' + url
        
        # 验证并返回规范化的URL
        if is_valid_url(url):
            return url
        
        logger.warning(f"Could not normalize URL: {url}")
        return None
        
    except Exception as e:
        logger.error(f"Error normalizing URL {url}: {e}")
        return None

async def get_favicon_url_async(session: aiohttp.ClientSession, base_url: str) -> Optional[str]:
    """
    异步尝试从网页HTML中解析出favicon的URL。
    
    Args:
        session: aiohttp.ClientSession 对象，用于复用连接
        base_url: 网页的基础URL
        
    Returns:
        favicon的完整URL，如果找不到则返回None
    """
    try:
        # 参数验证
        if not session or not is_valid_url(base_url):
            logger.warning(f"Invalid parameters for favicon fetching: {base_url}")
            return None
        
        logger.debug(f"Fetching favicon for URL: {base_url}")
        
        # 规范化URL
        normalized_url = normalize_url(base_url)
        if not normalized_url:
            logger.warning(f"Failed to normalize URL: {base_url}")
            return None
        
        # 尝试从HTML中解析
        try:
            async with session.get(
                normalized_url, 
                timeout=DEFAULT_TIMEOUT,
                allow_redirects=True,
                max_redirects=MAX_REDIRECTS
            ) as response:
                if response.status != 200:
                    logger.warning(f"Failed to fetch HTML, status: {response.status} for {normalized_url}")
                else:
                    # 检查内容类型
                    content_type = response.headers.get('content-type', '')
                    if 'text/html' not in content_type:
                        logger.warning(f"Not HTML content: {content_type} for {normalized_url}")
                    else:
                        text = await response.text()
                        favicon_url = _extract_favicon_from_html(normalized_url, text)
                        if favicon_url:
                            logger.debug(f"Found favicon in HTML: {favicon_url}")
                            return favicon_url
        except aiohttp.ClientError as e:
            logger.warning(f"Error fetching HTML from {normalized_url}: {e}")
        except asyncio.TimeoutError:
            logger.warning(f"Timeout fetching HTML from {normalized_url}")
        except Exception as e:
            logger.error(f"Unexpected error fetching HTML from {normalized_url}: {e}")
        
        # 如果HTML中没找到，尝试常见路径
        logger.debug(f"Trying common favicon paths for {normalized_url}")
        common_favicon_url = await _try_common_favicon_paths(session, normalized_url)
        if common_favicon_url:
            logger.debug(f"Found favicon at common path: {common_favicon_url}")
            return common_favicon_url
        
        logger.info(f"No favicon found for {normalized_url}")
        return None
        
    except Exception as e:
        logger.error(f"Error in get_favicon_url_async for {base_url}: {e}")
        return None

def _extract_favicon_from_html(base_url: str, html_content: str) -> Optional[str]:
    """
    从HTML内容中提取favicon URL
    
    Args:
        base_url: 基础URL
        html_content: HTML内容
        
    Returns:
        favicon URL，如果找不到则返回None
    """
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # 按优先级顺序查找
        icon_link = (
            # 查找带有icon相关rel属性的link标签
            soup.find('link', rel=lambda x: x and isinstance(x, (str, list)) and 
                     (('icon' in x.lower()) if isinstance(x, str) else 
                      any('icon' in rel.lower() for rel in x))
            ) or 
            # 查找带有shortcut相关rel属性的link标签
            soup.find('link', rel=lambda x: x and isinstance(x, (str, list)) and 
                     (('shortcut' in x.lower()) if isinstance(x, str) else 
                      any('shortcut' in rel.lower() for rel in x))
            ) or 
            # 查找特定类型的图标
            soup.find('link', attrs={'type': 'image/x-icon'}) or 
            soup.find('link', attrs={'type': 'image/png'}) or
            soup.find('link', attrs={'type': 'image/svg+xml'}) or
            # Windows磁贴图像
            soup.find('meta', attrs={'name': 'msapplication-TileImage'})
        )

        if icon_link:
            icon_href = icon_link.get('href') or icon_link.get('content')
            if icon_href:
                full_url = urljoin(base_url, icon_href)
                # 确保URL有效
                if is_valid_url(full_url):
                    return full_url
        
        return None
        
    except Exception as e:
        logger.error(f"Error extracting favicon from HTML: {e}")
        return None

async def _try_common_favicon_paths(session: aiohttp.ClientSession, base_url: str) -> Optional[str]:
    """
    尝试常见的favicon路径
    
    Args:
        session: aiohttp.ClientSession对象
        base_url: 基础URL
        
    Returns:
        找到的favicon URL，如果没有找到则返回None
    """
    try:
        # 创建任务列表
        tasks = []
        checked_urls = set()
        
        for path in COMMON_FAVICON_PATHS:
            potential_url = urljoin(base_url, path)
            
            # 避免重复检查
            if potential_url in checked_urls:
                continue
            checked_urls.add(potential_url)
            
            # 创建检查任务
            task = _check_favicon_url(session, potential_url)
            tasks.append(task)
        
        # 并发检查所有路径，但限制并发数
        semaphore = asyncio.Semaphore(5)  # 最多5个并发请求
        async def bounded_check(url):
            async with semaphore:
                return await _check_favicon_url(session, url)
        
        # 等待所有任务完成
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 查找第一个成功的结果
        for result in results:
            if result:
                return result
        
        return None
        
    except Exception as e:
        logger.error(f"Error trying common favicon paths for {base_url}: {e}")
        return None

async def _check_favicon_url(session: aiohttp.ClientSession, url: str) -> Optional[str]:
    """
    检查指定URL是否是有效的favicon
    
    Args:
        session: aiohttp.ClientSession对象
        url: 要检查的URL
        
    Returns:
        如果是有效的favicon，返回URL，否则返回None
    """
    try:
        # 首先使用HEAD请求检查
        async with session.head(
            url, 
            timeout=aiohttp.ClientTimeout(total=3),
            allow_redirects=True
        ) as head_response:
            if head_response.status == 200:
                # 检查Content-Type
                content_type = head_response.headers.get('content-type', '').lower()
                
                # 检查是否是有效的图片类型
                if any(mime in content_type for mime in VALID_IMAGE_MIME_TYPES):
                    # 对于某些服务器，可能需要检查Content-Length（避免过大的文件）
                    content_length = head_response.headers.get('content-length')
                    if content_length:
                        try:
                            size = int(content_length)
                            if size > 5 * 1024 * 1024:  # 5MB限制
                                logger.warning(f"Favicon too large: {size} bytes at {url}")
                                return None
                        except ValueError:
                            pass
                    
                    # 返回最终重定向后的URL
                    return str(head_response.url)
                else:
                    logger.debug(f"Not an image favicon: {content_type} at {url}")
        
        return None
        
    except aiohttp.ClientError as e:
        logger.debug(f"Client error checking favicon at {url}: {e}")
    except asyncio.TimeoutError:
        logger.debug(f"Timeout checking favicon at {url}")
    except Exception as e:
        logger.error(f"Unexpected error checking favicon at {url}: {e}")
    
    return None

async def download_file_async(session: aiohttp.ClientSession, url: str, 
                             save_path: str, chunk_size: int = 8192) -> Optional[str]:
    """
    异步下载文件
    
    Args:
        session: aiohttp.ClientSession对象
        url: 文件URL
        save_path: 保存路径
        chunk_size: 下载块大小
        
    Returns:
        成功返回保存路径，失败返回None
    """
    try:
        logger.debug(f"Starting download from {url} to {save_path}")
        
        async with session.get(
            url, 
            timeout=DEFAULT_TIMEOUT,
            allow_redirects=True,
            max_redirects=MAX_REDIRECTS
        ) as response:
            response.raise_for_status()
            
            # 获取文件大小
            content_length = response.headers.get('content-length')
            total_size = int(content_length) if content_length else None
            
            downloaded = 0
            
            # 创建目录（如果不存在）
            os.makedirs(os.path.dirname(os.path.abspath(save_path)), exist_ok=True)
            
            # 写入文件
            with open(save_path, 'wb') as f:
                async for chunk in response.content.iter_chunked(chunk_size):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        
                        # 可以在这里添加进度报告逻辑
            
            logger.info(f"Successfully downloaded file from {url} to {save_path}")
            return save_path
            
    except aiohttp.ClientError as e:
        logger.error(f"Client error downloading {url}: {e}")
    except asyncio.TimeoutError:
        logger.error(f"Timeout downloading {url}")
    except IOError as e:
        logger.error(f"IO error saving file to {save_path}: {e}")
    except Exception as e:
        logger.error(f"Unexpected error downloading {url}: {e}")
    
    return None

def create_aiohttp_session() -> Optional[aiohttp.ClientSession]:
    """
    创建配置良好的aiohttp会话
    
    Returns:
        配置好的ClientSession对象
    """
    try:
        # 创建SSL上下文
        ssl_context = create_ssl_context()
        
        # 创建会话
        session = aiohttp.ClientSession(
            timeout=DEFAULT_TIMEOUT,
            connector=aiohttp.TCPConnector(
                ssl=ssl_context,
                limit=10,  # 最大并发连接数
                limit_per_host=5,  # 每个主机的最大并发连接数
                enable_cleanup_closed=True,
                force_close=True
            ),
            raise_for_status=False,  # 不自动抛出异常，让调用者处理
            headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '  
                            '(KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
        )
        
        return session
        
    except Exception as e:
        logger.error(f"Error creating aiohttp session: {e}")
        return None

# 同步API包装（使用事件循环运行异步函数）
async def _run_sync_async_function(coro):
    """运行异步函数并等待其完成"""
    return await coro

def get_favicon_url_sync(base_url: str) -> Optional[str]:
    """
    同步版本的获取favicon函数
    
    Args:
        base_url: 网页的基础URL
        
    Returns:
        favicon的完整URL，如果找不到则返回None
    """
    try:
        # 获取或创建事件循环
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        async def fetch_favicon():
            async with create_aiohttp_session() as session:
                if session:
                    return await get_favicon_url_async(session, base_url)
                return None
        
        return loop.run_until_complete(fetch_favicon())
        
    except Exception as e:
        logger.error(f"Error in get_favicon_url_sync for {base_url}: {e}")
        return None

# 辅助函数：获取URL的域名
def get_domain(url: str) -> Optional[str]:
    """
    从URL中提取域名
    
    Args:
        url: URL字符串
        
    Returns:
        域名部分，如果解析失败返回None
    """
    try:
        if not url:
            return None
        parsed = urlparse(url)
        return parsed.netloc
    except Exception as e:
        logger.error(f"Error extracting domain from {url}: {e}")
        return None

# 辅助函数：安全地引用URL
def safe_quote_url(url: str) -> Optional[str]:
    """
    安全地对URL进行引用编码
    
    Args:
        url: 原始URL
        
    Returns:
        编码后的URL
    """
    try:
        if not url:
            return None
        return quote(url, safe='/:?=&')
    except Exception as e:
        logger.error(f"Error quoting URL {url}: {e}")
        return None

# 辅助函数：安全地解码URL
def safe_unquote_url(url: str) -> Optional[str]:
    """
    安全地对URL进行解码
    
    Args:
        url: 编码的URL
        
    Returns:
        解码后的URL
    """
    try:
        if not url:
            return None
        return unquote(url)
    except Exception as e:
        logger.error(f"Error unquoting URL {url}: {e}")
        return None
