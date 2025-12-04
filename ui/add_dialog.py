# quick_launcher/ui/add_dialog.py
import logging
import re
import os
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QComboBox,
                             QLineEdit, QPushButton, QFileDialog, QLabel, QMessageBox)
from PyQt6.QtCore import pyqtSignal, Qt
from utils.file_utils import validate_file_path

# 配置日志
logger = logging.getLogger(__name__)

class AddDialog(QDialog):
    shortcut_added = pyqtSignal(str, str, str) # type, name, path

    def __init__(self):
        super().__init__()
        self.setWindowTitle("添加快捷方式")
        self.setModal(True)
        self.resize(400, 150)
        self.setMinimumSize(380, 140)
        
        # 输入验证状态
        self._is_valid = False

        layout = QVBoxLayout()

        form_layout = QFormLayout()

        self.type_combo = QComboBox()
        self.type_combo.addItems(["网页", "程序"])
        form_layout.addRow("类型:", self.type_combo)

        self.name_edit = QLineEdit()
        form_layout.addRow("名称:", self.name_edit)

        self.path_edit = QLineEdit()
        self.path_button = QPushButton("浏览...")
        path_hbox = QHBoxLayout()
        path_hbox.addWidget(self.path_edit)
        path_hbox.addWidget(self.path_button)
        form_layout.addRow("路径/URL:", path_hbox)

        layout.addLayout(form_layout)

        button_layout = QHBoxLayout()
        self.ok_button = QPushButton("确定")
        self.cancel_button = QPushButton("取消")
        button_layout.addStretch()
        button_layout.addWidget(self.ok_button)
        button_layout.addWidget(self.cancel_button)
        layout.addLayout(button_layout)

        self.setLayout(layout)

        # 连接信号
        self.type_combo.currentTextChanged.connect(self.on_type_changed)
        self.path_button.clicked.connect(self.on_browse_clicked)
        self.ok_button.clicked.connect(self.on_ok_clicked)
        self.cancel_button.clicked.connect(self.reject)
        
        # 添加输入验证信号
        self.name_edit.textChanged.connect(self.validate_inputs)
        self.path_edit.textChanged.connect(self.validate_inputs)

        self.on_type_changed(self.type_combo.currentText()) # 初始化
        self.validate_inputs()  # 初始化验证状态

    def on_type_changed(self, text):
        """根据类型切换路径输入提示"""
        try:
            if text == "网页":
                self.path_edit.setPlaceholderText("https://example.com")
                self.path_button.setEnabled(False)
                self.path_button.setToolTip("网页类型不支持文件浏览")
            else: # 程序
                self.path_edit.setPlaceholderText("C:/Path/To/Program.exe")
                self.path_button.setEnabled(True)
                self.path_button.setToolTip("浏览并选择程序文件")
        except Exception as e:
            logger.error(f"Error in on_type_changed: {e}")

    def on_browse_clicked(self):
        """浏览文件按钮点击事件"""
        try:
            if self.type_combo.currentText() == "程序":
                # PyQt6中使用正确的方式获取文件
                file_path, _ = QFileDialog.getOpenFileName(
                    self, "选择程序", "", "可执行文件 (*.exe);;所有文件 (*)"
                )
                
                if file_path:
                    # 验证选择的文件
                    if validate_file_path(file_path):
                        self.path_edit.setText(file_path)
                        logger.debug(f"Selected file: {file_path}")
                        
                        # 从文件路径中提取程序名称（如果名称输入框为空）
                        if not self.name_edit.text().strip():
                            # 获取文件名（不含扩展名）
                            program_name = os.path.splitext(os.path.basename(file_path))[0]
                            self.name_edit.setText(program_name)
                            logger.debug(f"Auto-filled program name: {program_name}")
                    else:
                        QMessageBox.warning(self, "选择失败", "所选文件不存在或无法访问")
                        logger.warning(f"Selected invalid file: {file_path}")
        except Exception as e:
            logger.error(f"Error browsing file: {e}")
            QMessageBox.critical(self, "错误", f"浏览文件时出错: {str(e)}")

    def on_ok_clicked(self):
        """确定按钮点击事件"""
        try:
            shortcut_type = "web" if self.type_combo.currentText() == "网页" else "program"
            name = self.name_edit.text().strip()
            path = self.path_edit.text().strip()

            # 再次验证输入
            if not self.validate_inputs():
                QMessageBox.warning(self, "输入错误", "请检查并修正输入内容")
                return

            # 处理URL格式
            if shortcut_type == "web" and not path.startswith(('http://', 'https://')):
                path = 'https://' + path
                logger.info(f"Auto-added HTTPS prefix to URL: {path}")

            logger.info(f"Adding shortcut: {shortcut_type} - {name}")
            self.shortcut_added.emit(shortcut_type, name, path)
            self.accept()
        except Exception as e:
            logger.error(f"Error adding shortcut: {e}")
            QMessageBox.critical(self, "错误", f"添加快捷方式时出错: {str(e)}")
    
    def validate_inputs(self):
        """验证用户输入"""
        try:
            shortcut_type = "web" if self.type_combo.currentText() == "网页" else "program"
            name = self.name_edit.text().strip()
            path = self.path_edit.text().strip()
            
            # 重置样式
            self._reset_input_styles()
            
            # 验证名称
            if not name:
                self._highlight_invalid_input(self.name_edit, "名称不能为空")
                self._is_valid = False
                return False
                
            # 验证名称长度
            if len(name) > 50:
                self._highlight_invalid_input(self.name_edit, "名称长度不能超过50个字符")
                self._is_valid = False
                return False
                
            # 验证路径
            if not path:
                self._highlight_invalid_input(self.path_edit, "路径不能为空")
                self._is_valid = False
                return False
            
            # 根据类型验证路径
            if shortcut_type == "program" and not validate_file_path(path):
                # 不立即高亮，让用户有时间输入完整路径
                pass
            elif shortcut_type == "web":
                # URL验证
                test_path = path if path.startswith(('http://', 'https://')) else 'https://' + path
                if not self._is_valid_url(test_path):
                    self._highlight_invalid_input(self.path_edit, "URL格式无效")
                    self._is_valid = False
                    return False
            
            # 所有验证通过
            self._is_valid = True
            return True
            
        except Exception as e:
            logger.error(f"Error validating inputs: {e}")
            self._is_valid = False
            return False
    
    def _is_valid_url(self, url):
        """使用正则表达式验证URL格式"""
        try:
            pattern = re.compile(
                r'^(?:http|ftp)s?://'  # http:// or https://
                r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+(?:[A-Z]{2,6}\.?|[A-Z0-9-]{2,}\.?)|'  # domain
                r'localhost|'  # localhost
                r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # IP
                r'(?::\d+)?'  # optional port
                r'(?:/?|[/?]\S*)$', re.IGNORECASE)
            return bool(pattern.match(url))
        except Exception:
            return False
    
    def _highlight_invalid_input(self, widget, tooltip_text):
        """高亮显示无效的输入框"""
        widget.setStyleSheet("border: 1px solid #e74c3c; background-color: #fee;")
        widget.setToolTip(tooltip_text)
    
    def _reset_input_styles(self):
        """重置输入框样式"""
        self.name_edit.setStyleSheet("padding: 4px; border-radius: 3px; border: 1px solid #ccc;")
        self.path_edit.setStyleSheet("padding: 4px; border-radius: 3px; border: 1px solid #ccc;")
        self.name_edit.setToolTip("")
        self.path_edit.setToolTip("")
        
    def reset(self):
        """重置对话框内容为初始状态"""
        try:
            # 重置类型为默认值
            self.type_combo.setCurrentIndex(0)  # 设置为"网页"
            # 清空输入框
            self.name_edit.clear()
            self.path_edit.clear()
            # 重置样式
            self._reset_input_styles()
            # 重新初始化类型相关设置
            self.on_type_changed(self.type_combo.currentText())
            # 重置验证状态
            self._is_valid = False
            # 重新验证以更新按钮状态
            self.validate_inputs()
        except Exception as e:
            logger.error(f"Error resetting dialog: {e}")
    
    def keyPressEvent(self, event):
        """处理键盘事件"""
        if event.key() == Qt.Key.Key_Escape:
            self.reject()
        elif event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
            if self._is_valid:
                self.on_ok_clicked()
        else:
            super().keyPressEvent(event)