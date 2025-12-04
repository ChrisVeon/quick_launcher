# quick_launcher/ui/settings_dialog.py
import logging
import os
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QSpinBox,
    QPushButton, QCheckBox, QGroupBox, QFileDialog, QMessageBox,
    QTabWidget, QComboBox, QSlider, QLineEdit, QWidget
)
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QFont

# 配置日志
logger = logging.getLogger(__name__)

class SettingsDialog(QDialog):
    """设置对话框类"""
    settings_changed = pyqtSignal(int, int)  # 发送grid_columns和icon_size两个整数参数    
    # 缓存操作信号
    refresh_cache = pyqtSignal()
    clear_cache = pyqtSignal()

    def __init__(self, grid_columns=None, icon_size=None, parent=None):
        """初始化设置对话框
        
        Args:
            grid_columns: 网格列数
            icon_size: 图标大小
            parent: 父窗口组件
        """
        super().__init__(parent)
        # 存储设置值
        self.grid_columns = grid_columns if grid_columns is not None else 4
        self.icon_size = icon_size if icon_size is not None else 64
        self.original_settings = None
        self.setWindowTitle("设置")
        self.setModal(True)
        self.resize(450, 400)
        self.setMinimumSize(400, 350)

        # 初始化UI和加载设置
        try:
            self.init_ui()
            self.load_settings()
        except Exception as e:
            logger.error(f"Error initializing settings dialog: {e}")
            QMessageBox.critical(self, "初始化错误", f"无法初始化设置界面: {str(e)}")
    
    def init_ui(self):
        """初始化用户界面"""
        # 创建标签页控件
        self.tab_widget = QTabWidget()
        
        # 创建各个设置页面
        self.display_tab = self._create_display_tab()
        self.cache_tab = self._create_cache_tab()
        self.about_tab = self._create_about_tab()
        
        # 添加标签页
        self.tab_widget.addTab(self.display_tab, "显示设置")
        self.tab_widget.addTab(self.cache_tab, "缓存管理")
        self.tab_widget.addTab(self.about_tab, "关于")
        
        # 创建按钮布局
        button_layout = QHBoxLayout()
        self.ok_button = QPushButton("确定")
        self.cancel_button = QPushButton("取消")
        
        button_layout.addStretch()
        button_layout.addWidget(self.ok_button)
        button_layout.addWidget(self.cancel_button)
        
        # 创建主布局
        main_layout = QVBoxLayout()
        main_layout.addWidget(self.tab_widget)
        main_layout.addLayout(button_layout)
        
        self.setLayout(main_layout)
        
        # 连接信号
        self.ok_button.clicked.connect(self.on_ok_clicked)
        self.cancel_button.clicked.connect(self.reject)

    def _create_display_tab(self):
        """创建显示设置标签页"""
        tab = QWidget()
        layout = QVBoxLayout()
        
        # 显示设置组
        display_group = QGroupBox("显示选项")
        display_layout = QFormLayout()
        
        # 网格列数设置
        self.grid_cols_spin = QSpinBox()
        self.grid_cols_spin.setRange(2, 8)
        self.grid_cols_spin.setSingleStep(1)
        display_layout.addRow("网格列数:", self.grid_cols_spin)
        
        # 图标大小设置
        self.icon_size_spin = QSpinBox()
        self.icon_size_spin.setRange(32, 128)
        self.icon_size_spin.setSingleStep(8)
        display_layout.addRow("图标大小 (像素):", self.icon_size_spin)
        
        # 标签字体大小设置
        self.label_font_size_spin = QSpinBox()
        self.label_font_size_spin.setRange(8, 16)
        self.label_font_size_spin.setSingleStep(1)
        display_layout.addRow("标签字体大小:", self.label_font_size_spin)
        
        # 窗口透明度设置
        transparency_layout = QHBoxLayout()
        self.transparency_slider = QSlider(Qt.Orientation.Horizontal)
        self.transparency_slider.setRange(50, 100)
        self.transparency_slider.setSingleStep(1)
        self.transparency_value_label = QLabel("100%")
        transparency_layout.addWidget(self.transparency_slider)
        transparency_layout.addWidget(self.transparency_value_label)
        
        # 连接透明度滑块信号
        self.transparency_slider.valueChanged.connect(self._on_transparency_changed)
        
        display_layout.addRow("窗口透明度:", transparency_layout)
        
        # 显示工具提示
        self.show_tooltips_checkbox = QCheckBox("显示快捷方式工具提示")
        display_layout.addRow(self.show_tooltips_checkbox)
        
        display_group.setLayout(display_layout)
        
        layout.addWidget(display_group)
        layout.addStretch()
        
        tab.setLayout(layout)
        return tab
    
    def _create_cache_tab(self):
        """创建缓存管理标签页"""
        tab = QWidget()
        layout = QVBoxLayout()
        
        # 缓存设置组
        cache_group = QGroupBox("图标缓存设置")
        cache_layout = QFormLayout()
        
        # 缓存有效期设置
        self.cache_ttl_spin = QSpinBox()
        self.cache_ttl_spin.setRange(1, 365)
        self.cache_ttl_spin.setSingleStep(1)
        self.cache_ttl_spin.setSuffix(" 天")
        cache_layout.addRow("缓存有效期:", self.cache_ttl_spin)
        
        # 缓存大小限制设置
        self.cache_size_limit_spin = QSpinBox()
        self.cache_size_limit_spin.setRange(50, 1024)
        self.cache_size_limit_spin.setSingleStep(50)
        self.cache_size_limit_spin.setSuffix(" MB")
        cache_layout.addRow("缓存大小限制:", self.cache_size_limit_spin)
        
        # 刷新缓存按钮
        refresh_layout = QHBoxLayout()
        self.refresh_cache_button = QPushButton("立即刷新缓存")
        refresh_layout.addWidget(self.refresh_cache_button)
        
        # 清空缓存按钮
        self.clear_cache_button = QPushButton("清空所有缓存")
        self.clear_cache_button.setStyleSheet("background-color: #f8d7da; color: #721c24;")
        refresh_layout.addWidget(self.clear_cache_button)
        
        cache_layout.addRow(refresh_layout)
        
        # 连接按钮信号
        self.refresh_cache_button.clicked.connect(self._on_refresh_cache_clicked)
        self.clear_cache_button.clicked.connect(self._on_clear_cache_clicked)
        
        cache_group.setLayout(cache_layout)
        
        layout.addWidget(cache_group)
        layout.addStretch()
        
        tab.setLayout(layout)
        return tab
    
    def _create_about_tab(self):
        """创建关于标签页"""
        tab = QWidget()
        layout = QVBoxLayout()
        
        # 程序信息
        info_layout = QVBoxLayout()
        info_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        title_label = QLabel("Quick Launcher")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        version_label = QLabel("版本 1.0.0")
        version_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        description_label = QLabel("简单高效的快捷方式启动器")
        description_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        info_layout.addWidget(title_label)
        info_layout.addWidget(version_label)
        info_layout.addWidget(description_label)
        info_layout.addStretch()
        
        layout.addLayout(info_layout)
        tab.setLayout(layout)
        return tab
    
    def _on_transparency_changed(self, value):
        """处理透明度滑块变化"""
        self.transparency_value_label.setText(f"{value}%")
    
    def _on_refresh_cache_clicked(self):
        """刷新缓存按钮点击事件"""
        try:
            reply = QMessageBox.question(
                self,
                "刷新缓存",
                "确定要刷新所有图标缓存吗？这将重新下载所有网页图标。",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                logger.info("User initiated cache refresh")
                self.refresh_cache.emit()
                QMessageBox.information(self, "刷新成功", "图标缓存已开始刷新")
        except Exception as e:
            logger.error(f"Error refreshing cache: {e}")
            QMessageBox.critical(self, "刷新失败", f"刷新缓存时出错: {str(e)}")
    
    def _on_clear_cache_clicked(self):
        """清空缓存按钮点击事件"""
        try:
            reply = QMessageBox.question(
                self,
                "清空缓存",
                "确定要清空所有图标缓存吗？此操作无法撤销。",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                logger.info("User initiated cache clearing")
                self.clear_cache.emit()
                QMessageBox.information(self, "清空成功", "所有图标缓存已清空")
        except Exception as e:
            logger.error(f"Error clearing cache: {e}")
            QMessageBox.critical(self, "清空失败", f"清空缓存时出错: {str(e)}")
    
    def load_settings(self):
        """加载当前配置"""
        try:
            # 创建默认配置
            current_config = {
                "grid_columns": self.grid_columns,
                "icon_size": self.icon_size,
                "label_font_size": 12,
                "window_opacity": 1.0,
                "show_tooltips": True,
                "cache_ttl_days": 7,
                "cache_size_limit_mb": 100
            }
            self.original_settings = current_config.copy()
            
            # 加载显示设置
            self.grid_cols_spin.setValue(current_config["grid_columns"])
            self.icon_size_spin.setValue(current_config["icon_size"])
            self.label_font_size_spin.setValue(current_config["label_font_size"])
            self.transparency_slider.setValue(int(current_config["window_opacity"] * 100))
            self._on_transparency_changed(self.transparency_slider.value())
            self.show_tooltips_checkbox.setChecked(current_config["show_tooltips"])
            
            # 加载缓存设置
            self.cache_ttl_spin.setValue(current_config["cache_ttl_days"])
            self.cache_size_limit_spin.setValue(current_config["cache_size_limit_mb"])
            
            logger.debug("Settings loaded successfully")
            
        except Exception as e:
            logger.error(f"Error loading settings: {e}")
            QMessageBox.warning(self, "加载错误", f"无法加载当前设置: {str(e)}")
    
    def collect_settings(self):
        """收集用户设置"""
        return {
            "grid_columns": self.grid_cols_spin.value(),
            "icon_size": self.icon_size_spin.value(),
            "label_font_size": self.label_font_size_spin.value(),
            "window_opacity": self.transparency_slider.value() / 100.0,
            "show_tooltips": self.show_tooltips_checkbox.isChecked(),
            "cache_ttl_days": self.cache_ttl_spin.value(),
            "cache_size_limit_mb": self.cache_size_limit_spin.value()
        }
    
    def validate_settings(self):
        """验证用户设置"""
        # 基本验证已经通过控件的范围限制实现
        return True
    
    def on_ok_clicked(self):
        """确定按钮点击事件"""
        try:
            # 验证设置
            if not self.validate_settings():
                QMessageBox.warning(self, "验证失败", "请检查并修正无效的设置项")
                return
            
            # 收集设置
            new_settings = self.collect_settings()
            
            # 检查设置是否有变更
            if new_settings == self.original_settings:
                QMessageBox.information(self, "无变更", "设置未发生变化")
                return
            
            # 发送设置已更改信号，只发送grid_columns和icon_size两个参数
            self.settings_changed.emit(
                new_settings["grid_columns"],
                new_settings["icon_size"]
            )
            
            # 关闭对话框
            QMessageBox.information(self, "保存成功", "设置已成功保存")
            self.accept()
            
        except Exception as e:
            logger.error(f"Error saving settings: {e}")
            QMessageBox.critical(self, "保存失败", f"保存设置时出错: {str(e)}")
    
    def keyPressEvent(self, event):
        """处理键盘事件"""
        if event.key() == Qt.Key.Key_Escape:
            self.reject()
        elif event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
            if event.modifiers() == Qt.KeyboardModifier.ControlModifier:
                self.on_ok_clicked()
        else:
            super().keyPressEvent(event)