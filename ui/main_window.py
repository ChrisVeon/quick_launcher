# quick_launcher/ui/main_window.py
import asyncio
import os
import logging
import sys
import re
from PyQt6.QtWidgets import (QMainWindow, QWidget, QGridLayout, QPushButton, QVBoxLayout,
                             QHBoxLayout, QScrollArea, QFrame, QMenu, QMessageBox, QInputDialog, QLabel, QApplication)
from PyQt6.QtCore import Qt, pyqtSignal, QEvent, QFileInfo, QTimer, QSize, QMimeData, QObject # 添加 QTimer 用于延迟加载
from PyQt6.QtGui import QIcon, QPixmap, QAction, QFont, QPainter, QDrag
from ui.add_dialog import AddDialog
from ui.settings_dialog import SettingsDialog
from shortcut_manager import ShortcutManager
import qasync # 确保 qasync 已安装并在此导入，以便在 async 函数中使用 asyncio.create_task

# 配置日志
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

class ShortcutButton(QWidget):
    """自定义快捷方式按钮，使用垂直布局确保文本在图标下方"""
    right_clicked = pyqtSignal(object) # 传递自身实例
    clicked = pyqtSignal()  # 模拟QPushButton的clicked信号
    drag_started = pyqtSignal(object) # 拖拽开始信号，传递自身实例

    def __init__(self, shortcut_data, parent=None):
        super().__init__(parent)
        try:
            self.shortcut_data = shortcut_data
            
            # 创建垂直布局
            self.layout = QVBoxLayout(self)
            self.layout.setContentsMargins(5, 5, 5, 5)
            self.layout.setSpacing(1)
            
            # 创建图标标签
            self.icon_label = QLabel()
            self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            # 设置图标标签不接受鼠标事件，让整个按钮处理
            self.icon_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            self.layout.addWidget(self.icon_label)
            
            # 创建文本标签
            self.text_label = QLabel(shortcut_data['name'])
            self.text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.text_label.setWordWrap(True)
            self.text_label.setStyleSheet("font-size: 12px;")
            # 设置文本标签不接受鼠标事件，让整个按钮处理
            self.text_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            self.layout.addWidget(self.text_label)
            
            # 设置整体样式，移除分隔边框，确保图标和文字作为一个整体
            self.setStyleSheet("""
                QWidget {
                    background-color: white;
                    border: 1px solid #ddd;
                    border-radius: 8px;
                    padding: 5px;
                }
                QWidget:hover {
                    border-color: #3498db;
                    background-color: rgba(52, 152, 219, 0.1);
                }
                QWidget[dragging="true"] {
                    background-color: rgba(52, 152, 219, 0.3);
                    border-color: #3498db;
                    border-style: dashed;
                }
                QLabel {
                    border: none;
                    background: transparent;
                }
            """)
            
            # 设置默认图标
            self._current_icon = QIcon()
            self._icon_size = QSize(64, 64)
            
            # 初始化时显示一个空白占位符
            self.update_icon_display()
            
            # 设置提示
            self.setToolTip(shortcut_data['path'])
            self.setToolTipDuration(1000)
            
            # 设置右键菜单
            self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            self.customContextMenuRequested.connect(self.show_context_menu)
            
            # 设置最小尺寸
            self.setMinimumSize(60, 60)
            
            # 启用拖拽支持
            self.setAcceptDrops(True)
            self._drag_start_pos = None
        except Exception as e:
            logger.error(f"Error initializing ShortcutButton: {e}")

    def update_icon_display(self):
        """更新图标显示"""
        try:
            # 创建一个QPixmap来显示图标
            pixmap = QPixmap(self._icon_size)
            pixmap.fill(Qt.GlobalColor.transparent)
            
            if not self._current_icon.isNull():
                # 从图标获取pixmap并绘制
                icon_pixmap = self._current_icon.pixmap(self._icon_size)
                painter = QPainter(pixmap)
                painter.drawPixmap(0, 0, icon_pixmap)
                painter.end()
            
            self.icon_label.setPixmap(pixmap)
        except Exception as e:
            logger.error(f"Error updating icon display: {e}")
            
    def setIcon(self, icon):
        """设置图标"""
        self._current_icon = icon
        self.update_icon_display()
        
    def setIconSize(self, size):
        """设置图标大小"""
        self._icon_size = size
        self.update_icon_display()
        
    def mousePressEvent(self, event):
        try:
            if event.button() == Qt.MouseButton.RightButton:
                self.right_clicked.emit(self)
            elif event.button() == Qt.MouseButton.LeftButton:
                # 记录拖拽起始位置
                self._drag_start_pos = event.pos()
                # 注意：暂时不发射clicked信号，将在mouseReleaseEvent中判断是否是点击还是拖拽
                # 这样可以避免拖拽时触发图标
                pass
            # 调用父类的mousePressEvent以确保正常的事件传播
            super().mousePressEvent(event)
        except Exception as e:
            logger.error(f"Error in mousePressEvent: {e}")
    
    def mouseReleaseEvent(self, event):
        try:
            # 检查是否是左键释放且有拖拽起始位置（意味着可能是点击操作）
            if event.button() == Qt.MouseButton.LeftButton and self._drag_start_pos:
                # 计算移动距离
                distance = (event.pos() - self._drag_start_pos).manhattanLength()
                # 如果移动距离很小（小于拖拽阈值），则视为点击操作
                if distance < 4:  # 使用与拖拽相同的阈值
                    self.clicked.emit()
                # 无论如何都重置拖拽起始位置
                self._drag_start_pos = None
            # 调用父类的mouseReleaseEvent
            super().mouseReleaseEvent(event)
        except Exception as e:
            logger.error(f"Error in mouseReleaseEvent: {e}")
            self._drag_start_pos = None
    
    def mouseMoveEvent(self, event):
        try:
            # 检查是否按下了左键并且移动距离足够
            if event.button() != Qt.MouseButton.NoButton or not self._drag_start_pos:
                super().mouseMoveEvent(event)
                return
                
            # 计算移动距离，使用固定的拖拽距离阈值（通常为4像素）
            distance = (event.pos() - self._drag_start_pos).manhattanLength()
            # 如果移动距离超过阈值，则开始拖拽
            if distance >= 4:
                self._start_drag()
        except Exception as e:
            logger.error(f"Error in mouseMoveEvent: {e}")
    
    def _start_drag(self):
        try:
            # 创建拖拽对象
            drag = QDrag(self)
            mime_data = QMimeData()
            
            # 设置MIME数据，存储快捷方式ID
            mime_data.setText(f"shortcut:{self.shortcut_data['id']}")
            drag.setMimeData(mime_data)
            
            # 设置拖拽时的图标
            pixmap = QPixmap(self.size())
            self.render(pixmap)
            drag.setPixmap(pixmap)
            drag.setHotSpot(self._drag_start_pos)
            
            # 设置拖拽状态
            self.setProperty("dragging", True)
            self.style().unpolish(self)
            self.style().polish(self)
            
            # 发出拖拽开始信号
            self.drag_started.emit(self)
            
            # 执行拖拽
            result = drag.exec(Qt.DropAction.MoveAction)
            
            # 拖拽结束后恢复状态
            self.setProperty("dragging", False)
            self.style().unpolish(self)
            self.style().polish(self)
            self._drag_start_pos = None
        except Exception as e:
            logger.error(f"Error in _start_drag: {e}")
            self._drag_start_pos = None
    
    def dragEnterEvent(self, event):
        try:
            # 只接受包含快捷方式数据的拖拽
            if event.mimeData().hasText() and event.mimeData().text().startswith("shortcut:"):
                # 不接受自己拖给自己
                if event.source() != self:
                    event.acceptProposedAction()
                    # 高亮显示目标位置
                    self.setStyleSheet("""
                        QWidget {
                            background-color: rgba(52, 152, 219, 0.2);
                            border: 2px solid #3498db;
                            border-radius: 8px;
                            padding: 5px;
                        }
                        QLabel {
                            border: none;
                            background: transparent;
                        }
                    """)
        except Exception as e:
            logger.error(f"Error in dragEnterEvent: {e}")
            event.ignore()
    
    def dragLeaveEvent(self, event):
        try:
            # 恢复默认样式
            self.setStyleSheet("""
                QWidget {
                    background-color: white;
                    border: 1px solid #ddd;
                    border-radius: 8px;
                    padding: 5px;
                }
                QWidget:hover {
                    border-color: #3498db;
                    background-color: rgba(52, 152, 219, 0.1);
                }
                QLabel {
                    border: none;
                    background: transparent;
                }
            """)
            event.accept()
        except Exception as e:
            logger.error(f"Error in dragLeaveEvent: {e}")
    
    def dropEvent(self, event):
        try:
            # 恢复默认样式
            self.setStyleSheet("""
                QWidget {
                    background-color: white;
                    border: 1px solid #ddd;
                    border-radius: 8px;
                    padding: 5px;
                }
                QWidget:hover {
                    border-color: #3498db;
                    background-color: rgba(52, 152, 219, 0.1);
                }
                QLabel {
                    border: none;
                    background: transparent;
                }
            """)
            
            # 检查MIME数据
            if event.mimeData().hasText() and event.mimeData().text().startswith("shortcut:"):
                # 获取被拖拽的快捷方式ID
                source_id = event.mimeData().text().split(":")[1]
                target_id = self.shortcut_data['id']
                
                # 不处理拖到自己身上的情况
                if source_id != target_id:
                    # 通知主窗口处理位置交换
                    main_window = self.window()
                    if hasattr(main_window, 'handle_shortcut_drop'):
                        main_window.handle_shortcut_drop(source_id, target_id)
                    
                    event.acceptProposedAction()
        except Exception as e:
            logger.error(f"Error in dropEvent: {e}")
            event.ignore()
    
    # 右键菜单由父组件处理
  
    def show_context_menu(self, pos):
        """显示右键菜单"""
        menu = QMenu(self)
        edit_action = QAction("编辑", self)
        delete_action = QAction("删除", self)
        open_loc_action = QAction("打开所在位置", self)

        # 连接动作
        edit_action.triggered.connect(self.edit_shortcut)
        delete_action.triggered.connect(self.delete_shortcut)
        open_loc_action.triggered.connect(self.open_location)

        menu.addAction(edit_action)
        menu.addAction(delete_action)
        
        # 仅对网页类型快捷方式添加自定义图标选项
        if self.shortcut_data['type'] == 'web':
            menu.addSeparator()
            custom_icon_action = QAction("自定义图标", self)
            clear_custom_icon_action = QAction("清除自定义图标", self)
            
            custom_icon_action.triggered.connect(self.customize_icon)
            clear_custom_icon_action.triggered.connect(self.clear_custom_icon)
            
            menu.addAction(custom_icon_action)
            menu.addAction(clear_custom_icon_action)
        
        menu.addSeparator()
        menu.addAction(open_loc_action)

        menu.exec(self.mapToGlobal(pos))

    def edit_shortcut(self):
        """编辑快捷方式名称"""
        try:
            new_name, ok = QInputDialog.getText(self, "编辑名称", "新的名称:", text=self.shortcut_data['name'])
            if ok and new_name:
                # 使用父窗口的 shortcut_manager 来更新
                main_window = self.window()
                if hasattr(main_window, 'shortcut_manager'):
                    success = main_window.shortcut_manager.update_shortcut(self.shortcut_data['id'], name=new_name)
                    if success:
                        self.shortcut_data['name'] = new_name
                        self.setText(new_name)
                        logger.info(f"Shortcut name updated: {self.shortcut_data['id']}")
                    else:
                        QMessageBox.warning(self, "更新失败", "无法更新快捷方式名称")
        except Exception as e:
            logger.error(f"Error editing shortcut: {e}")
            QMessageBox.critical(self, "错误", f"编辑快捷方式时出错: {str(e)}")

    def delete_shortcut(self):
        """删除快捷方式"""
        try:
            reply = QMessageBox.question(self, "确认删除", 
                                       f"确定要删除 '{self.shortcut_data['name']}' 吗？",
                                       QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                # 使用父窗口的 shortcut_manager 来删除
                main_window = self.window()
                if hasattr(main_window, 'shortcut_manager'):
                    main_window.shortcut_manager.remove_shortcut(self.shortcut_data['id'])
                    # 让主窗口重新布局
                    if hasattr(main_window, 'refresh_layout'):
                        main_window.refresh_layout()
                    logger.info(f"Shortcut deleted: {self.shortcut_data['id']}")
        except Exception as e:
            logger.error(f"Error deleting shortcut: {e}")
            QMessageBox.critical(self, "错误", f"删除快捷方式时出错: {str(e)}")

    def open_location(self):
        """打开快捷方式所在位置"""
        try:
            path = self.shortcut_data['path']
            if self.shortcut_data['type'] == 'program':
                directory = os.path.dirname(path)
                if os.path.isdir(directory):
                    try:
                        os.startfile(directory) # Windows specific
                    except Exception as e:
                        logger.error(f"Failed to open directory: {e}")
                        QMessageBox.warning(self, "打开失败", f"无法打开位置: {directory}")
                else:
                    QMessageBox.information(self, "信息", f"无法打开位置: {directory}")
            else: # web
                QMessageBox.information(self, "信息", f"网页快捷方式无本地位置: {path}")
        except Exception as e:
            logger.error(f"Error opening location: {e}")
            QMessageBox.critical(self, "错误", f"打开位置时出错: {str(e)}")
    
    def customize_icon(self):
        """自定义图标"""
        try:
            from PyQt6.QtWidgets import QFileDialog, QMessageBox
            # 打开文件选择对话框
            file_path, _ = QFileDialog.getOpenFileName(
                self, 
                "选择图标文件",
                "",
                "图片文件 (*.png *.jpg *.jpeg *.bmp *.ico *.svg);;所有文件 (*)"
            )
            
            if file_path:
                # 使用父窗口的 shortcut_manager 来更新
                main_window = self.window()
                if hasattr(main_window, 'shortcut_manager'):
                    success = main_window.shortcut_manager.update_shortcut(
                        self.shortcut_data['id'], 
                        custom_icon_path=file_path
                    )
                    if success:
                        # 更新本地数据
                        self.shortcut_data['custom_icon_path'] = file_path
                        # 刷新主窗口布局以显示新图标
                        main_window.refresh_layout()
                        QMessageBox.information(self, "成功", "自定义图标已设置")
                    else:
                        QMessageBox.warning(self, "更新失败", "无法设置自定义图标")
        except Exception as e:
            logger.error(f"Error customizing icon: {e}")
            QMessageBox.critical(self, "错误", f"自定义图标时出错: {str(e)}")
    
    def clear_custom_icon(self):
        """清除自定义图标"""
        try:
            from PyQt6.QtWidgets import QMessageBox
            # 使用父窗口的 shortcut_manager 来更新
            main_window = self.window()
            if hasattr(main_window, 'shortcut_manager'):
                success = main_window.shortcut_manager.update_shortcut(
                    self.shortcut_data['id'], 
                    custom_icon_path=""
                )
                if success:
                    # 更新本地数据
                    self.shortcut_data['custom_icon_path'] = ""
                    # 刷新主窗口布局以显示默认图标
                    main_window.refresh_layout()
                    QMessageBox.information(self, "成功", "自定义图标已清除")
                else:
                    QMessageBox.warning(self, "更新失败", "无法清除自定义图标")
        except Exception as e:
            logger.error(f"Error clearing custom icon: {e}")
            QMessageBox.critical(self, "错误", f"清除自定义图标时出错: {str(e)}")

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        try:
            self.setWindowTitle("Quick Launcher")
            self.setGeometry(100, 100, 800, 600)
            # 设置最小窗口大小，确保能放下至少一个图标按钮
            self.setMinimumSize(200, 200)  # 足够容纳一个图标按钮的最小尺寸
            
            # 设置窗口图标 - 使用与应用程序一致的图标加载逻辑
            try:
                # 方法1：使用应用程序图标（优先级最高）
                app_icon = QApplication.windowIcon()
                if not app_icon.isNull() and app_icon.availableSizes():
                    self.setWindowIcon(app_icon)
                    logger.info("Main window icon inherited from application icon")
                else:
                    logger.warning("Application icon is not valid, trying to load from files directly")
                    
                    # 方法2：直接加载图标文件，使用统一的工具函数
                    import os
                    from utils.file_utils import load_icon_from_paths
                    
                    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                    icon_dir = os.path.join(base_dir, 'resources', 'icons')
                    
                    # 使用与main.py相同的图标路径结构
                    icon_paths = {
                        'ico': os.path.join(icon_dir, 'QuickLauncher.ico'),
                        'png': os.path.join(icon_dir, 'QuickLauncher.png'),
                        'simple_ico': os.path.join(icon_dir, 'simple_icon.ico')
                    }
                    
                    window_icon = load_icon_from_paths(icon_paths)
                    if window_icon:
                        self.setWindowIcon(window_icon)
                        logger.info("Main window icon set from files")
                    else:
                        logger.warning("Failed to set window icon from any file source")
            except Exception as e:
                logger.error(f"Error setting window icon: {e}")
            
            # 启用拖拽支持
            self.setAcceptDrops(True)
            
            # 初始化重要属性
            self.load_ui_task = None
            self.icon_fetch_tasks = []
            self.defer_ui_load = True
            
            # 创建UI
            self.setup_ui()
            
            # 初始化快捷方式管理器
            self.shortcut_manager = ShortcutManager()
            
            # 监听添加对话框信号
            self.add_dialog = AddDialog()
            self.add_dialog.shortcut_added.connect(self.on_shortcut_added)
            
            logger.info("MainWindow initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize MainWindow: {e}")
            QMessageBox.critical(self, "初始化错误", f"程序初始化失败: {str(e)}")
    
    def setup_ui(self):
        """设置用户界面"""
        try:
            central_widget = QWidget()
            self.setCentralWidget(central_widget)

            main_layout = QVBoxLayout(central_widget)
            main_layout.setContentsMargins(10, 10, 10, 10)

            # 滚动区域用于放置快捷方式网格
            self.scroll_area = QScrollArea()
            self.scroll_area.setWidgetResizable(True)
            self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            
            self.scroll_widget = QWidget()
            self.grid_layout = QGridLayout(self.scroll_widget)
            self.grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
            self.grid_layout.setSpacing(10)
            
            self.scroll_area.setWidget(self.scroll_widget)
            main_layout.addWidget(self.scroll_area)

            # 添加悬浮按钮
            self.add_button = QPushButton("+")
            self.add_button.setStyleSheet(
                "QPushButton {"
                "   background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #6200ee, stop:1 #3700b3); "
                "   color: white; border: none; "
                "   border-radius: 30px; width: 60px; height: 60px; "
                "   font-size: 28px; font-weight: bold;"
                "   border: 2px solid #ffffff;"
                "}"
                "QPushButton:hover { "
                "   background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #7b1fa2, stop:1 #4a148c);"
                "   border-color: #e3f2fd;"
                "}"
                "QPushButton:pressed { "
                "   background-color: #03dac6;"
                "   border-color: #80deea;"
                "}"
            )
            self.add_button.setParent(central_widget) # 设置父部件为中央窗口部件
            self.add_button.setGeometry(0, 0, 56, 56) # 初始位置，稍后在resizeEvent中调整
            self.add_button.clicked.connect(self.open_add_dialog)

            # 创建设置菜单
            settings_menu = self.menuBar().addMenu("设置")
            
            # 添加应用设置菜单项
            settings_action = QAction("应用设置", self)
            settings_action.setToolTip("调整应用程序的基本设置，如网格列数、图标大小等")
            settings_action.triggered.connect(self.open_settings_dialog)
            settings_menu.addAction(settings_action)
            
            # 添加清理缓存菜单项
            clear_cache_action = QAction("清理缓存", self)
            clear_cache_action.setToolTip("清理所有缓存的图标和临时数据，释放磁盘空间")
            clear_cache_action.triggered.connect(self.clear_all_caches)
            settings_menu.addAction(clear_cache_action)
            
            # 设置全局样式
            self.setStyleSheet("""
                QMainWindow { background-color: #f5f5f5; }
                QScrollArea { background-color: transparent; }
                QScrollArea QWidget { background-color: transparent; }
            """)
            
        except Exception as e:
            logger.error(f"Error setting up UI: {e}")


    def showEvent(self, event):
        super().showEvent(event)
        if hasattr(self, 'defer_ui_load') and self.defer_ui_load:
            # 使用 QTimer 延迟一下，确保事件循环已经启动
            QTimer.singleShot(0, self._delayed_load_ui)
        else:
            # 窗口显示时，如果UI已加载，则更新网格列数
            QTimer.singleShot(100, self._update_grid_columns)
        event.accept()
    
    def _delayed_load_ui(self):
        """延迟加载UI，确保事件循环已启动"""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                logger.info("Event loop found, creating async load task")
                # 先更新网格列数，再加载UI
                self._update_grid_columns()
                self.load_ui_task = asyncio.ensure_future(self.async_load_shortcuts_ui())
                self.defer_ui_load = False
            else:
                logger.warning("Event loop not running yet, deferring task creation")
                # 再次延迟
                QTimer.singleShot(100, self._delayed_load_ui)
        except Exception as e:
            logger.error(f"Error creating load_ui_task: {e}")

    def dragEnterEvent(self, event):
        """处理拖放进入事件"""
        try:
            # 检查是否有文件被拖入
            if event.mimeData().hasUrls():
                event.acceptProposedAction()
                # 显示拖放反馈
                self.setStyleSheet("""
                    QMainWindow { background-color: #e8f5e9; }
                    QScrollArea { background-color: transparent; }
                    QScrollArea QWidget { background-color: transparent; }
                """)
        except Exception as e:
            logger.error(f"Error in dragEnterEvent: {e}")
            event.ignore()
    
    def dragLeaveEvent(self, event):
        """处理拖放离开事件"""
        try:
            # 恢复窗口样式
            self.setStyleSheet("""
                QMainWindow { background-color: #f5f5f5; }
                QScrollArea { background-color: transparent; }
                QScrollArea QWidget { background-color: transparent; }
            """)
            event.accept()
        except Exception as e:
            logger.error(f"Error in dragLeaveEvent: {e}")
    
    def dragMoveEvent(self, event):
        """处理拖放移动事件"""
        try:
            if event.mimeData().hasUrls():
                event.acceptProposedAction()
        except Exception as e:
            logger.error(f"Error in dragMoveEvent: {e}")
            event.ignore()
    
    def dropEvent(self, event):
        """处理拖放释放事件"""
        try:
            # 恢复窗口样式
            self.setStyleSheet("""
                QMainWindow { background-color: #f5f5f5; }
                QScrollArea { background-color: transparent; }
                QScrollArea QWidget { background-color: transparent; }
            """)
            
            # 获取拖放的文件URL
            if event.mimeData().hasUrls():
                urls = event.mimeData().urls()
                for url in urls:
                    file_path = url.toLocalFile()
                    # 处理拖放的文件（稍后实现）
                    self._handle_dropped_file(file_path)
                event.acceptProposedAction()
        except Exception as e:
            logger.error(f"Error in dropEvent: {e}")
            event.ignore()
    
    def closeEvent(self, event: QEvent):
        """处理窗口关闭事件"""
        logger.info("MainWindow closing")
        
        # 取消所有任务
        if hasattr(self, 'load_ui_task') and not self.load_ui_task.done():
            logger.info("Cancelling UI load task")
            self.load_ui_task.cancel()
            
        # 取消所有图标获取任务
        if hasattr(self, 'icon_fetch_tasks'):
            logger.info(f"Cancelling {len(self.icon_fetch_tasks)} icon fetch tasks")
            for task in list(self.icon_fetch_tasks):  # 使用list()避免在迭代时修改集合
                if not task.done():
                    task.cancel()
            self.icon_fetch_tasks.clear()
        
        # 清理图标缓存
        if hasattr(self, 'shortcut_manager'):
            logger.info("Clearing icon cache")
            self.shortcut_manager.clear_icon_cache()
        
        # 清空布局中的所有部件，确保它们被正确销毁
        self.clear_layout()
        
        # 断开所有信号连接
        try:
            # 获取所有信号连接并断开
            for attr_name in dir(self):
                attr = getattr(self, attr_name)
                if hasattr(attr, 'disconnect') and callable(attr.disconnect):
                    try:
                        attr.disconnect()
                    except (TypeError, RuntimeError):
                        # 忽略已经断开或不可断开的信号
                        pass
        except Exception as e:
            logger.error(f"Error disconnecting signals: {e}")
        
        # 明确设置父对象为None，帮助垃圾回收
        for child in self.findChildren(QObject):
            child.setParent(None)
        
        logger.info("MainWindow closed successfully with thorough cleanup")
        event.accept()

    def resizeEvent(self, event):
        """窗口大小改变时，调整悬浮按钮位置并根据窗口宽度动态调整网格列数"""
        super().resizeEvent(event)
        # 将按钮定位到右下角
        button_size = self.add_button.sizeHint()
        margin = 20
        self.add_button.move(
            self.width() - button_size.width() - margin,
            self.height() - button_size.height() - margin
        )
        
        # 根据窗口宽度计算合适的列数
        self._update_grid_columns()
        
    def _update_grid_columns(self):
        """根据窗口宽度计算并更新网格列数"""
        try:
            # 获取滚动区域的可用宽度（减去边距和间距）
            available_width = self.scroll_area.viewport().width()
            
            # 获取图标大小和间距设置
            settings = self.shortcut_manager.get_settings()
            icon_size = settings.get('icon_size', 64)
            grid_spacing = self.grid_layout.spacing()
            
            # 计算按钮宽度（与create_shortcut_button方法中的计算保持一致）
            button_width = max(icon_size + 20, 100)
            
            # 计算最大可能的列数
            # 当窗口宽度小于等于按钮宽度时，强制使用1列
            if available_width <= button_width:
                max_columns = 1
            else:
                # 考虑间距因素：每列需要一个间距，最后一列后不需要间距
                max_columns = max(1, available_width // (button_width + grid_spacing))
            
            # 确保列数不会太少或太多
            max_columns = min(max(max_columns, 1), 8)  # 限制最少1列，最多8列
            
            # 获取当前设置的列数
            current_columns = settings.get('grid_columns', 4)
            
            # 如果计算出的列数与当前设置不同，则更新
            if max_columns != current_columns:
                self.shortcut_manager.update_settings(grid_columns=max_columns)
                logger.info(f"Grid columns updated to: {max_columns} based on window width")
                # 重新加载布局以应用新的列数
                self.refresh_layout()
        except Exception as e:
            logger.error(f"Error updating grid columns: {e}")

    async def async_load_shortcuts_ui(self):
        """异步从配置加载快捷方式并创建UI按钮"""
        try:
            settings = self.shortcut_manager.get_settings()
            icon_size = settings.get('icon_size', 64)
            grid_cols = settings.get('grid_columns', 4)

            # 清空当前布局
            self.clear_layout()
            
            shortcuts = self.shortcut_manager.get_all_shortcuts()
            logger.info(f"Loading {len(shortcuts)} shortcuts")
            
            # 批量添加按钮，避免频繁UI更新
            buttons_to_add = []
            for i, shortcut in enumerate(shortcuts):
                btn = self.create_shortcut_button(shortcut, icon_size)
                row = i // grid_cols
                col = i % grid_cols
                buttons_to_add.append((btn, row, col, shortcut))
            
            # 一次性添加所有按钮到布局
            for btn, row, col, shortcut in buttons_to_add:
                self.grid_layout.addWidget(btn, row, col)
                
                # 尝试加载已缓存的图标，优先检查自定义图标
                custom_icon_path = shortcut.get('custom_icon_path')
                if custom_icon_path:
                    # 检查自定义图标文件是否存在
                    if os.path.exists(custom_icon_path):
                        pixmap = QPixmap(custom_icon_path)
                        if not pixmap.isNull():
                            scaled_pixmap = pixmap.scaled(icon_size, icon_size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                            btn.setIcon(QIcon(scaled_pixmap))
                            btn.setIconSize(scaled_pixmap.size())
                        else:
                            # 如果自定义图标文件损坏，尝试使用默认图标获取逻辑
                            logger.warning(f"Custom icon file exists but is invalid: {custom_icon_path}")
                            task = asyncio.create_task(self.async_fetch_and_update_icon(btn, shortcut))
                            self.icon_fetch_tasks.append(task)
                            task.add_done_callback(self._cleanup_task)
                    else:
                        # 如果自定义图标文件不存在，尝试使用默认图标获取逻辑
                        logger.warning(f"Custom icon file not found: {custom_icon_path}")
                        task = asyncio.create_task(self.async_fetch_and_update_icon(btn, shortcut))
                        self.icon_fetch_tasks.append(task)
                        task.add_done_callback(self._cleanup_task)
                else:
                    # 检查默认图标路径
                    icon_path = shortcut.get('icon_path')
                    if icon_path:
                        # 检查图标文件是否存在
                        if os.path.exists(icon_path):
                            pixmap = QPixmap(icon_path)
                            if not pixmap.isNull():
                                scaled_pixmap = pixmap.scaled(icon_size, icon_size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                                btn.setIcon(QIcon(scaled_pixmap))
                                btn.setIconSize(scaled_pixmap.size())
                            else:
                                # 如果缓存文件损坏，尝试重新获取
                                logger.warning(f"Icon file exists but is invalid: {icon_path}")
                                task = asyncio.create_task(self.async_fetch_and_update_icon(btn, shortcut))
                                self.icon_fetch_tasks.append(task)
                                task.add_done_callback(self._cleanup_task)
                        else:
                            # 如果缓存文件不存在，尝试重新获取
                            logger.warning(f"Icon file not found: {icon_path}")
                            task = asyncio.create_task(self.async_fetch_and_update_icon(btn, shortcut))
                            self.icon_fetch_tasks.append(task)
                            task.add_done_callback(self._cleanup_task)
                    else:
                        # 如果没有缓存路径，尝试获取
                        task = asyncio.create_task(self.async_fetch_and_update_icon(btn, shortcut))
                        self.icon_fetch_tasks.append(task)
                        task.add_done_callback(self._cleanup_task)

                # 连接按钮点击事件前先断开之前的连接，避免重复连接
                if shortcut['type'] == 'web':
                    try:
                        btn.clicked.disconnect()
                    except TypeError:
                        pass  # 如果没有连接，忽略错误
                    btn.clicked.connect(lambda url=shortcut['path']: self._open_shortcut(url))
                elif shortcut['type'] == 'program':
                    try:
                        btn.clicked.disconnect()
                    except TypeError:
                        pass  # 如果没有连接，忽略错误
                    btn.clicked.connect(lambda path=shortcut['path']: self._open_shortcut(path))
                    
                    # 连接拖拽开始信号
                    btn.drag_started.connect(self._on_drag_started)
                    
            logger.info("Shortcuts UI loaded successfully")
            
        except Exception as e:
            logger.error(f"Error loading shortcuts UI: {e}")
            QMessageBox.critical(self, "加载错误", f"加载快捷方式时出错: {str(e)}")
    
    def _open_shortcut(self, path_or_url):
        """打开快捷方式，增加错误处理和跨平台支持"""
        try:
            import webbrowser
            import subprocess
            
            # 检查是否为URL
            if path_or_url.startswith(('http://', 'https://')):
                # 使用默认浏览器打开URL
                logger.info(f"Opening URL: {path_or_url}")
                webbrowser.open(path_or_url)
            else:
                # 检查文件是否存在
                if not os.path.exists(path_or_url):
                    logger.error(f"File not found: {path_or_url}")
                    QMessageBox.critical(self, "打开失败", f"文件不存在: {path_or_url}")
                    return
                
                # 检查文件是否可执行
                if not os.access(path_or_url, os.X_OK):
                    logger.warning(f"File is not executable: {path_or_url}, trying to open with default application")
                
                # 跨平台打开文件
                if os.name == 'nt':  # Windows
                    logger.info(f"Opening file with Windows startfile: {path_or_url}")
                    os.startfile(path_or_url)
                elif os.name == 'posix':  # macOS and Linux
                    logger.info(f"Opening file with platform-specific method: {path_or_url}")
                    if sys.platform == 'darwin':  # macOS
                        subprocess.run(['open', path_or_url], check=True)
                    else:  # Linux
                        subprocess.run(['xdg-open', path_or_url], check=True)
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to open shortcut with subprocess: {path_or_url}, error: {e}")
            QMessageBox.critical(self, "打开失败", f"无法打开: {path_or_url}\n错误: 命令执行失败")
        except Exception as e:
            logger.error(f"Failed to open shortcut: {path_or_url}, error: {e}")
            QMessageBox.critical(self, "打开失败", f"无法打开: {path_or_url}\n错误: {str(e)}")
    
    def _cleanup_task(self, task):
        """清理完成的任务"""
        if task in self.icon_fetch_tasks:
            self.icon_fetch_tasks.remove(task)
    
    def clear_layout(self):
        """清空网格布局中的所有部件"""
        try:
            for i in reversed(range(self.grid_layout.count())):
                item = self.grid_layout.itemAt(i)
                if item and item.widget():
                    widget = item.widget()
                    widget.hide()
                    widget.deleteLater()
        except Exception as e:
            logger.error(f"Error clearing layout: {e}")


    async def async_fetch_and_update_icon(self, button, shortcut_data):
        """异步获取图标并更新指定按钮"""
        shortcut_id = shortcut_data['id']
        shortcut_type = shortcut_data['type']

        try:
            # 使用 shortcut_manager 获取图标（带内存缓存）
            pixmap = await self.shortcut_manager.fetch_icon_for_shortcut(shortcut_data)
            
            if pixmap:
                # 获取当前设置的图标大小
                settings = self.shortcut_manager.get_settings()
                icon_size = settings.get('icon_size', 64)
                
                # 缩放图标到合适大小
                scaled_pixmap = pixmap.scaled(
                    icon_size, icon_size,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
                
                # 更新按钮
                button.setIcon(QIcon(scaled_pixmap))
                button.setIconSize(scaled_pixmap.size())
                button.update()
                logger.debug(f"Icon updated for button: {button.shortcut_data['name']}")
            else:
                logger.warning(f"Failed to fetch icon for: {shortcut_id}")
                # 设置默认图标
                button.setIcon(self._get_default_icon(shortcut_type))
                button.setIconSize(button.size() * 0.6) # 设置合适的图标大小
                button.update()
                
        except asyncio.CancelledError:
            logger.info(f"Icon fetch task cancelled for: {shortcut_id}")
        except Exception as e:
            logger.error(f"Error in async_fetch_and_update_icon for {shortcut_id}: {e}")
    
    def _get_default_icon(self, shortcut_type):
        """获取默认图标"""
        try:
            # 创建一个简单的默认图标
            pixmap = QPixmap(64, 64)
            pixmap.fill(Qt.GlobalColor.lightGray)
            
            # 根据类型设置不同颜色
            if shortcut_type == 'web':
                pixmap.fill(Qt.GlobalColor.blue)
            elif shortcut_type == 'program':
                pixmap.fill(Qt.GlobalColor.green)
                
            return QIcon(pixmap)
        except Exception:
            return QIcon()


    def create_shortcut_button(self, shortcut_data, icon_size):
        """创建一个快捷方式按钮"""
        try:
            btn = ShortcutButton(shortcut_data)
            # 计算按钮大小（留出图标和文字空间）- 垂直布局需要更大的高度
            button_width = max(icon_size + 20, 100)  # 最小宽度
            button_height = icon_size + 80  # 进一步增加高度以确保文本有足够空间
            btn.setFixedSize(button_width, button_height)
            
            # 只设置图标大小，不覆盖样式
            btn.setIconSize(QSize(icon_size, icon_size))
            
            # 确保字体大小合适
            font = btn.font()
            font.setPointSize(10)
            btn.setFont(font)
            
            # 明确设置按钮的图标对齐方式
            btn.setProperty("iconAlignment", Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
            btn.setProperty("text-align", "center")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
            
            return btn
        except Exception as e:
            logger.error(f"Error creating shortcut button: {e}")
            # 返回一个默认按钮作为后备
            return QPushButton("错误")


    def open_add_dialog(self):
        """打开添加对话框"""
        # 每次打开前重置对话框内容
        self.add_dialog.reset()
        self.add_dialog.exec()

    def on_shortcut_added(self, shortcut_type, name, path):
        """处理添加对话框发出的信号"""
        try:
            # 添加快捷方式
            new_shortcut = self.shortcut_manager.add_shortcut(shortcut_type, name, path)
            logger.info(f"New shortcut added: {new_shortcut['id']} - {name}")
            
            # 重新加载布局以保持顺序
            self.refresh_layout()
            
        except Exception as e:
            logger.error(f"Error adding shortcut: {e}")
            QMessageBox.critical(self, "添加失败", f"添加快捷方式时出错: {str(e)}")
    
    def refresh_layout(self):
        """重新加载布局"""
        try:
            # 取消当前的加载任务
            if hasattr(self, 'load_ui_task') and self.load_ui_task is not None and not self.load_ui_task.done():
                self.load_ui_task.cancel()
            
            # 重新启动加载任务
            self.load_ui_task = asyncio.ensure_future(self.async_load_shortcuts_ui())
        except Exception as e:
            logger.error(f"Error refreshing layout: {e}")


    def open_settings_dialog(self):
        """打开设置对话框"""
        settings = self.shortcut_manager.get_settings()
        dialog = SettingsDialog(settings['grid_columns'], settings['icon_size'])
        dialog.settings_changed.connect(self.on_settings_changed)
        dialog.exec()

    def on_settings_changed(self, new_grid_cols, new_icon_size):
        """处理设置对话框发出的信号"""
        try:
            # 更新设置
            self.shortcut_manager.update_settings(grid_columns=new_grid_cols, icon_size=new_icon_size)
            logger.info(f"Settings updated: grid_columns={new_grid_cols}, icon_size={new_icon_size}")
            
            # 清空图标缓存，强制重新获取图标
            self.shortcut_manager.clear_icon_cache()
            
            # 重新加载布局以应用新设置
            self.refresh_layout()
            
        except Exception as e:
            logger.error(f"Error applying new settings: {e}")
            QMessageBox.critical(self, "设置失败", f"应用设置时出错: {str(e)}")
            
    def clear_all_caches(self):
        """清理所有缓存"""
        try:
            # 清理内存图标缓存
            self.shortcut_manager.clear_icon_cache()
            
            # 可以在这里添加清理磁盘缓存的逻辑
            logger.info("All caches cleared")
            QMessageBox.information(self, "清理完成", "所有缓存已清理完成")
            
            # 重新加载UI以获取新图标
            self.refresh_layout()
            
        except Exception as e:
            logger.error(f"Error clearing caches: {e}")
            QMessageBox.critical(self, "清理失败", f"清理缓存时出错: {str(e)}")
    
    def _handle_dropped_file(self, file_path):
        """处理拖放的文件"""
        try:
            # 检查文件是否存在
            if not os.path.exists(file_path):
                logger.warning(f"Dropped file does not exist: {file_path}")
                QMessageBox.warning(self, "警告", "拖放的文件不存在。")
                return
            
            # 检查文件类型并处理
            file_info = QFileInfo(file_path)
            file_ext = file_info.suffix().lower()
            
            # 根据文件类型进行处理
            if file_ext == 'lnk':
                # 处理Windows快捷方式文件
                logger.info(f"Processing dropped shortcut: {file_path}")
                
                # 解析快捷方式获取目标路径
                target_path = self._parse_windows_shortcut(file_path)
                
                # 确保目标路径存在且不是快捷方式本身
                if target_path and os.path.exists(target_path) and not target_path.lower().endswith('.lnk'):
                    logger.info(f"Successfully parsed shortcut to real target: {target_path}")
                    # 从目标文件获取名称
                    target_file_info = QFileInfo(target_path)
                    display_name = target_file_info.baseName()  # 使用目标文件的名称
                    # 使用目标EXE文件路径添加快捷方式
                    self._add_program_shortcut(display_name, target_path)
                    logger.info(f"Added shortcut using target EXE path: {target_path}")
                    QMessageBox.information(self, "添加成功", f"已成功添加快捷方式，使用目标程序的原生图标。\n目标程序: {os.path.basename(target_path)}")
                else:
                    # 快捷方式解析失败或目标不存在
                    logger.warning(f"Failed to resolve shortcut to valid target: {file_path}")
                    # 提示用户安装pywin32以获得更好的快捷方式支持
                    message = "无法解析此快捷方式的目标路径。\n"
                    message += "建议: 安装pywin32包以获得更好的快捷方式支持。\n"
                    message += "命令: pip install pywin32"
                    QMessageBox.warning(self, "快捷方式解析失败", message)
            elif file_ext == 'exe' or self._is_executable_file(file_path):
                # 处理可执行文件
                # 从文件名获取名称（移除扩展名）
                display_name = file_info.baseName()
                self._add_program_shortcut(display_name, file_path)
            else:
                # 处理其他类型文件（如文档、图片等）
                # 从文件名获取名称
                display_name = file_info.fileName()
                self._add_program_shortcut(display_name, file_path)
            
        except Exception as e:
            logger.error(f"Error handling dropped file: {e}")
            QMessageBox.critical(self, "处理失败", f"处理拖放文件时出错: {str(e)}")
            # 解析错误时的处理
            if file_ext == 'lnk':
                QMessageBox.warning(self, "警告", "无法解析此快捷方式。")
    
    def _parse_windows_shortcut(self, lnk_path):
        """解析Windows快捷方式文件，获取目标路径"""
        try:
            # 确保输入是.lnk文件
            if not lnk_path.lower().endswith('.lnk'):
                logger.warning(f"Not a shortcut file: {lnk_path}")
                return lnk_path
                
            if sys.platform == 'win32':
                # 在Windows平台上优先使用win32com库解析快捷方式
                try:
                    import win32com.client
                    shell = win32com.client.Dispatch('WScript.Shell')
                    shortcut = shell.CreateShortCut(lnk_path)
                    target_path = shortcut.Targetpath
                    
                    # 清理路径（移除前后空格等）
                    target_path = target_path.strip()
                    
                    # 验证目标路径是否存在且不是快捷方式本身
                    if os.path.exists(target_path) and not target_path.lower().endswith('.lnk'):
                        logger.info(f"Successfully parsed shortcut to real target: {target_path}")
                        return target_path
                    else:
                        logger.warning(f"Parsed target path is invalid or not executable: {target_path}")
                except ImportError:
                    logger.warning("win32com module not available, please install pywin32 package for better shortcut support")
                    # 安装提示：pip install pywin32
                    # 尝试使用Windows命令行解析快捷方式作为备用方案
                    try:
                        import subprocess
                        # 使用PowerShell命令获取快捷方式目标
                        ps_command = f"(New-Object -ComObject WScript.Shell).CreateShortcut('{lnk_path.replace("'", "''")}').TargetPath"
                        result = subprocess.run(["powershell", "-Command", ps_command], capture_output=True, text=True)
                        if result.returncode == 0 and result.stdout.strip():
                            target_path = result.stdout.strip()
                            if os.path.exists(target_path) and not target_path.lower().endswith('.lnk'):
                                logger.info(f"Successfully parsed shortcut using PowerShell to: {target_path}")
                                return target_path
                    except Exception as ps_e:
                        logger.error(f"Error parsing shortcut with PowerShell: {ps_e}")
                except Exception as e:
                    logger.error(f"Error parsing shortcut with win32com: {e}")
                
            # 备用方法：尝试手动解析部分lnk文件结构
            # 这是一个简化版本，可能无法解析所有lnk文件
            try:
                with open(lnk_path, 'rb') as f:
                    content = f.read()
                    # 查找目标路径标志
                    try:
                        # 搜索常见的路径起始位置
                        path_start = content.find(b'\x00' * 22, 78)
                        if path_start != -1:
                            path_start += 22
                            # 读取直到下一个null字符
                            path_end = content.find(b'\x00', path_start)
                            if path_end != -1:
                                target_path = content[path_start:path_end].decode('utf-16le', errors='replace')
                                # 清理路径（移除多余的null字符和无效字符）
                                target_path = re.sub(r'\x00+', '', target_path)
                                if target_path and os.path.exists(target_path):
                                    logger.info(f"Successfully parsed shortcut to target using fallback: {target_path}")
                                    return target_path
                    except Exception as e:
                        logger.error(f"Error in fallback lnk parsing: {e}")
            except Exception as e:
                logger.error(f"Error opening shortcut file: {e}")
            
            # 如果所有解析方法都失败，返回原始路径作为备用
            logger.warning(f"Could not parse shortcut, using original path: {lnk_path}")
            return lnk_path
            
        except Exception as e:
            logger.error(f"Error parsing Windows shortcut: {e}")
            return lnk_path
    
    def _is_executable_file(self, file_path):
        """检查文件是否为可执行文件"""
        # 常见可执行文件扩展名
        executable_exts = {'exe', 'bat', 'cmd', 'com', 'msi', 'ps1', 'py', 'js', 'vbs'}
        file_ext = os.path.splitext(file_path)[1].lower().lstrip('.')
        return file_ext in executable_exts
    
    def _add_program_shortcut(self, name, path):
        """添加程序快捷方式到管理器中"""
        try:
            # 调用现有的添加快捷方式方法，确保使用正确的路径（对于快捷方式，这已经是目标路径）
            new_shortcut = self.shortcut_manager.add_shortcut('program', name, path)
            logger.info(f"New shortcut added via drag and drop: {new_shortcut['id']} - {name}, target path: {path}")
            
            # 重新加载布局以显示新添加的快捷方式
            # 这样会自动使用与手动添加相同的图标获取流程，确保从目标路径获取高清图标
            self.refresh_layout()
            
            # 显示添加成功的提示
            QMessageBox.information(self, "添加成功", f"已添加快捷方式: {name}")
            
        except Exception as e:
            logger.error(f"Error adding shortcut via drag and drop: {e}")
            QMessageBox.critical(self, "添加失败", f"添加快捷方式时出错: {str(e)}")
    
    def _on_drag_started(self, button):
        """处理拖拽开始事件"""
        logger.info(f"Drag started for shortcut: {button.shortcut_data['name']}")
    
    def handle_shortcut_drop(self, source_id, target_id):
        """处理快捷方式拖拽放置事件
        
        Args:
            source_id: 被拖拽的快捷方式ID
            target_id: 目标位置的快捷方式ID
        """
        try:
            logger.info(f"Handling shortcut drop: source_id={source_id}, target_id={target_id}")
            
            # 获取所有快捷方式
            shortcuts = self.shortcut_manager.get_all_shortcuts()
            
            # 找到源和目标的索引
            source_index = -1
            target_index = -1
            
            for i, shortcut in enumerate(shortcuts):
                if shortcut['id'] == source_id:
                    source_index = i
                if shortcut['id'] == target_id:
                    target_index = i
                
                # 如果两个索引都找到了，就可以退出循环
                if source_index != -1 and target_index != -1:
                    break
            
            # 只有当两个索引都有效时才继续处理
            if source_index != -1 and target_index != -1:
                # 从列表中移除源快捷方式
                source_shortcut = shortcuts.pop(source_index)
                
                # 重新插入到目标位置
                shortcuts.insert(target_index, source_shortcut)
                
                # 更新shortcut_manager中的顺序
                self.shortcut_manager.update_shortcuts_order(shortcuts)
                
                # 重新加载UI以反映新的顺序
                self.refresh_layout()
                
                logger.info(f"Shortcut order updated: {source_shortcut['name']} moved to position {target_index}")
            else:
                logger.warning("Could not find source or target shortcut in list")
                
        except Exception as e:
            logger.error(f"Error handling shortcut drop: {e}")
