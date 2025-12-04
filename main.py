# quick_launcher/main.py
import sys
import os
import asyncio
import qasync
import logging
import traceback
from datetime import datetime

# 将当前目录添加到 sys.path
if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtGui import QIcon
from ui.main_window import MainWindow
from utils.file_utils import create_directory_if_not_exists

# 设置应用程序图标路径 - 定义多个可能的图标格式以提高兼容性
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ICON_DIR = os.path.join(BASE_DIR, 'resources', 'icons')
ICON_PATHS = {
    'ico': os.path.join(ICON_DIR, 'QuickLauncher.ico'),
    'png': os.path.join(ICON_DIR, 'QuickLauncher.png'),
    'simple_ico': os.path.join(ICON_DIR, 'simple_icon.ico')
}

def setup_logging():
    """配置日志系统"""
    # 确保日志目录存在
    log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
    create_directory_if_not_exists(log_dir)
    
    # 生成日志文件名
    log_file = os.path.join(log_dir, f"quick_launcher_{datetime.now().strftime('%Y%m%d')}.log")
    
    # 配置日志格式
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    date_format = '%Y-%m-%d %H:%M:%S'
    
    # 创建日志器
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    
    # 清除已有的处理器
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # 添加文件处理器
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.INFO)
    file_formatter = logging.Formatter(log_format, date_format)
    file_handler.setFormatter(file_formatter)
    root_logger.addHandler(file_handler)
    
    # 添加控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter(log_format, date_format)
    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)
    
    logging.info("Logging system initialized")

def handle_uncaught_exception(exc_type, exc_value, exc_traceback):
    """处理未捕获的异常"""
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return
    
    # 记录异常
    error_msg = ''.join(traceback.format_exception(exc_type, exc_value, exc_traceback))
    logging.error(f"Uncaught exception:\n{error_msg}")
    
    # 显示错误对话框
    QMessageBox.critical(
        None,
        "程序错误",
        f"发生未预期的错误：\n{str(exc_value)}\n\n详细信息已记录到日志文件中。"
    )

async def main():
    """主函数：创建应用程序和主窗口"""
    logging.info("Starting Quick Launcher application")
    
    try:
        # 创建 QApplication 实例
        # qasync 会自动处理 QApplication 和 asyncio 事件循环的集成
        app = QApplication(sys.argv)
        app.setApplicationName("Quick Launcher")
        app.setApplicationVersion("1.0.0")
        
        # 设置应用程序图标 - 使用统一的工具函数
        from utils.file_utils import load_icon_from_paths, create_default_icon
        
        # 使用工具函数加载图标
        icon = load_icon_from_paths(ICON_PATHS)
        
        if icon:
            app.setWindowIcon(icon)
            logging.info("成功设置应用程序图标")
        else:
            logging.warning("无法从文件加载应用程序图标，使用默认图标")
            # 使用工具函数创建默认图标
            default_icon = create_default_icon()
            app.setWindowIcon(default_icon)
            logging.info("设置默认后备图标")
        
        # 设置异常处理器
        sys.excepthook = handle_uncaught_exception
        
        # 创建并显示主窗口
        logging.info("Creating main window")
        window = MainWindow()
        window.show()
        logging.info("Main window shown")

        # 创建一个 Future 来等待应用退出
        loop = asyncio.get_event_loop()
        future = loop.create_future()
        
        # 当应用退出时，设置 Future 的结果
        def on_quit():
            logging.info("Application is quitting")
            try:
                # 取消所有活跃的任务
                tasks = [task for task in asyncio.all_tasks(loop) if task is not asyncio.current_task()]
                for task in tasks:
                    task.cancel()
                logging.info(f"已取消 {len(tasks)} 个任务")
                
                # 立即设置future结果，不等待任务完成
                if not future.done():
                    future.set_result(None)
                    
                # 确保窗口被正确销毁
                for widget in QApplication.topLevelWidgets():
                    if hasattr(widget, 'destroy'):
                        widget.destroy()
                        
            except Exception as e:
                logging.error(f"Error during application shutdown: {e}")
        
        app.aboutToQuit.connect(on_quit)
        
        # 设置全局异常处理
        try:
            # 等待应用退出
            await future
            
            # 显式关闭事件循环
            if not loop.is_closed():
                try:
                    # 等待所有任务完成或取消
                    tasks = [task for task in asyncio.all_tasks(loop) if task is not asyncio.current_task()]
                    if tasks:
                        logging.info(f"等待 {len(tasks)} 个任务完成...")
                        # 使用较短的超时，避免无限等待
                        await asyncio.wait(tasks, timeout=1.0)
                except Exception as e:
                    logging.error(f"等待任务完成时出错: {e}")
                
                # 关闭事件循环
                loop.stop()
                logging.info("事件循环已停止")
                
        except asyncio.CancelledError:
            logging.info("Main task cancelled")
        except Exception as e:
            logging.error(f"Error in main loop: {e}")
            raise
            
    except Exception as e:
        logging.error(f"Failed to start application: {e}")
        QMessageBox.critical(
            None,
            "启动失败",
            f"应用程序启动失败：\n{str(e)}\n\n请检查日志文件获取详细信息。"
        )
        raise
    finally:
        logging.info("Application shutdown complete")

if __name__ == "__main__":
    try:
        # 配置日志系统
        setup_logging()
        
        # 使用 qasync.run 启动异步主循环
        logging.info("Initializing application")
        qasync.run(main())
    except KeyboardInterrupt:
        logging.info("Application interrupted by user")
        # 强制退出，确保进程完全终止
        os._exit(0)
    except SystemExit:
        # 正常退出
        logging.info("Application exited normally")
        # 强制退出，确保进程完全终止
        os._exit(0)
    except Exception as e:
        logging.critical(f"Fatal error: {e}")
        print(f"致命错误: {e}")
        print("详细信息已记录到日志文件中")
        # 强制退出，确保进程完全终止
        os._exit(1)