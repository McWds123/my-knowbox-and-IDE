# -*- coding: utf-8 -*-

"""KnowBox IDE模块 - 实现独立的集成开发环境"""

import sys
import os
import json
import subprocess
from datetime import datetime
from PyQt5.QtWidgets import (
    QMainWindow, QTabWidget, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QTreeView, QFileSystemModel, QAction, QMenu, QMenuBar, QToolBar,
    QStatusBar, QDockWidget, QLabel, QInputDialog, QMessageBox, QLineEdit,
    QPushButton, QFileDialog, QTextEdit, QListWidget, QListWidgetItem, QFontDialog, QComboBox, QActionGroup
)
from PyQt5.QtCore import Qt, QDir, pyqtSignal, QUrl, QProcess
from PyQt5.QtGui import QIcon, QFont, QColor, QStandardItemModel, QStandardItem

from knowbox.core import KnowledgeManager
from knowbox.code_editor import CodeEditorWidget


class FileBrowser(QDockWidget):
    """文件浏览器组件"""
    file_opened = pyqtSignal(str)
    folder_opened = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__("文件浏览器", parent)
        self.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        
        # 创建文件系统模型
        self.file_model = QFileSystemModel()
        self.file_model.setReadOnly(True)
        self.file_model.setRootPath(QDir.currentPath())
        
        # 创建树视图
        self.tree_view = QTreeView()
        self.tree_view.setModel(self.file_model)
        self.tree_view.setRootIndex(self.file_model.index(QDir.currentPath()))
        self.tree_view.setHeaderHidden(True)  # 隐藏表头
        self.tree_view.setColumnHidden(1, True)  # 隐藏大小列
        self.tree_view.setColumnHidden(2, True)  # 隐藏类型列
        self.tree_view.setColumnHidden(3, True)  # 隐藏修改日期列
        self.tree_view.doubleClicked.connect(self.on_double_clicked)
        
        # 设置当前目录显示
        self.current_dir_label = QLabel(f"当前目录: {QDir.currentPath()}")
        
        # 创建布局
        dock_layout = QVBoxLayout()
        dock_layout.addWidget(self.current_dir_label)
        dock_layout.addWidget(self.tree_view)
        
        # 创建主窗口部件
        dock_widget = QWidget()
        dock_widget.setLayout(dock_layout)
        self.setWidget(dock_widget)
        
    def set_directory(self, path):
        """设置文件浏览器的根目录"""
        if os.path.exists(path) and os.path.isdir(path):
            self.tree_view.setRootIndex(self.file_model.index(path))
            self.current_dir_label.setText(f"当前目录: {path}")
    
    def on_double_clicked(self, index):
        """双击文件或文件夹时的处理"""
        file_path = self.file_model.filePath(index)
        if os.path.isfile(file_path):
            self.file_opened.emit(file_path)
        else:
            self.folder_opened.emit(file_path)


class ProjectManager(QDockWidget):
    """项目管理器组件"""
    project_changed = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__("项目管理器", parent)
        self.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        
        self.current_project = None
        self.projects = self._load_projects()
        
        # 创建项目列表
        self.project_list = QListWidget()
        self.project_list.itemDoubleClicked.connect(self.on_project_selected)
        
        # 创建按钮
        self.new_project_btn = QPushButton("新建项目")
        self.new_project_btn.clicked.connect(self.new_project)
        
        self.open_project_btn = QPushButton("打开项目")
        self.open_project_btn.clicked.connect(self.open_project)
        
        self.remove_project_btn = QPushButton("移除项目")
        self.remove_project_btn.clicked.connect(self.remove_project)
        
        # 创建布局
        dock_layout = QVBoxLayout()
        dock_layout.addWidget(self.project_list)
        dock_layout.addWidget(self.new_project_btn)
        dock_layout.addWidget(self.open_project_btn)
        dock_layout.addWidget(self.remove_project_btn)
        
        # 创建主窗口部件
        dock_widget = QWidget()
        dock_widget.setLayout(dock_layout)
        self.setWidget(dock_widget)
        
        # 加载项目列表
        self._load_project_list()
        
    def _load_projects(self):
        """加载已保存的项目列表"""
        config_path = os.path.join(os.path.expanduser("~"), ".knowbox_ide", "config.json")
        if not os.path.exists(os.path.dirname(config_path)):
            os.makedirs(os.path.dirname(config_path))
        
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    return json.load(f).get("projects", [])
            except Exception:
                return []
        return []
    
    def _save_projects(self):
        """保存项目列表"""
        config_path = os.path.join(os.path.expanduser("~"), ".knowbox_ide", "config.json")
        config = {"projects": self.projects}
        try:
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存项目配置失败: {str(e)}")
    
    def _load_project_list(self):
        """加载项目列表到UI"""
        self.project_list.clear()
        for project in self.projects:
            item = QListWidgetItem(project["name"])
            item.setData(Qt.UserRole, project["path"])
            self.project_list.addItem(item)
    
    def new_project(self):
        """创建新项目"""
        name, ok = QInputDialog.getText(self, "新建项目", "输入项目名称:")
        if not ok or not name:
            return
        
        path = QFileDialog.getExistingDirectory(self, "选择项目目录")
        if not path:
            return
        
        # 检查项目是否已存在
        for project in self.projects:
            if project["path"] == path:
                QMessageBox.warning(self, "警告", "该目录已被添加为项目！")
                return
        
        # 创建项目配置文件
        project_config = os.path.join(path, ".knowbox_project.json")
        config = {
            "name": name,
            "created_at": datetime.now().isoformat(),
            "last_opened": datetime.now().isoformat()
        }
        
        try:
            with open(project_config, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            QMessageBox.warning(self, "错误", f"创建项目配置文件失败: {str(e)}")
            return
        
        # 添加到项目列表
        self.projects.append({"name": name, "path": path})
        self._save_projects()
        self._load_project_list()
    
    def open_project(self):
        """打开现有项目"""
        path = QFileDialog.getExistingDirectory(self, "选择项目目录")
        if not path:
            return
        
        # 检查是否存在项目配置文件
        project_config = os.path.join(path, ".knowbox_project.json")
        if not os.path.exists(project_config):
            name = os.path.basename(path)
            reply = QMessageBox.question(
                self, "确认",
                f"该目录不是KnowBox项目。是否将其添加为新项目？\n名称: {name}",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self.projects.append({"name": name, "path": path})
                self._save_projects()
                self._load_project_list()
            return
        
        # 读取项目配置
        try:
            with open(project_config, 'r', encoding='utf-8') as f:
                config = json.load(f)
            name = config.get("name", os.path.basename(path))
        except Exception:
            name = os.path.basename(path)
        
        # 更新最后打开时间
        config["last_opened"] = datetime.now().isoformat()
        try:
            with open(project_config, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
        
        # 检查项目是否已存在于列表中
        project_exists = False
        for i, project in enumerate(self.projects):
            if project["path"] == path:
                self.projects[i]["name"] = name
                project_exists = True
                break
        
        if not project_exists:
            self.projects.append({"name": name, "path": path})
        
        self._save_projects()
        self._load_project_list()
        
    def remove_project(self):
        """从列表中移除项目"""
        current_item = self.project_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "警告", "请先选择一个项目！")
            return
        
        path = current_item.data(Qt.UserRole)
        reply = QMessageBox.question(
            self, "确认",
            f"确定要从项目列表中移除'{current_item.text()}'吗？\n这不会删除实际文件。",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            for i, project in enumerate(self.projects):
                if project["path"] == path:
                    del self.projects[i]
                    break
            
            self._save_projects()
            self._load_project_list()
    
    def on_project_selected(self, item):
        """选择项目时的处理"""
        path = item.data(Qt.UserRole)
        self.current_project = path
        self.project_changed.emit(path)


class TerminalWidget(QWidget):
    """终端组件 - 内嵌真正的CMD或PowerShell"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.process = None
        self.terminal_type = "powershell"  # 默认使用PowerShell
        self.init_ui()
        self.init_terminal()
    
    def init_ui(self):
        """初始化终端界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 终端类型选择器
        terminal_type_layout = QHBoxLayout()
        terminal_type_layout.addWidget(QLabel("终端类型:"))
        self.terminal_type_combo = QComboBox()
        self.terminal_type_combo.addItems(["PowerShell", "CMD"])
        self.terminal_type_combo.currentIndexChanged.connect(self.on_terminal_type_changed)
        terminal_type_layout.addWidget(self.terminal_type_combo)
        terminal_type_layout.addStretch()
        
        # 终端输出区域
        self.output_text = QTextEdit()
        self.output_text.setReadOnly(True)
        self.output_text.setFont(QFont("Consolas", 10))
        self.output_text.setStyleSheet("background-color: #1E1E1E; color: #D4D4D4;")
        
        # 设置为可接受输入
        self.output_text.setFocusPolicy(Qt.StrongFocus)
        self.output_text.mousePressEvent = self.on_mouse_press
        self.output_text.keyPressEvent = self.on_key_press
        
        main_layout.addLayout(terminal_type_layout)
        main_layout.addWidget(self.output_text)
    
    def init_terminal(self):
        """初始化终端进程"""
        # 停止当前运行的进程
        if self.process and self.process.state() == QProcess.Running:
            self.process.terminate()
            self.process.waitForFinished(1000)
        
        # 创建新的进程
        self.process = QProcess(self)
        self.process.readyReadStandardOutput.connect(self.on_ready_read_stdout)
        self.process.readyReadStandardError.connect(self.on_ready_read_stderr)
        self.process.stateChanged.connect(self.on_state_changed)
        self.process.finished.connect(self.on_finished)
        
        # 配置进程
        if self.terminal_type == "powershell":
            # PowerShell配置
            self.process.start("powershell.exe", ["-NoLogo", "-NoProfile"])
        else:
            # CMD配置
            self.process.start("cmd.exe")
        
        # 清除输出
        self.output_text.clear()
    
    def on_terminal_type_changed(self, index):
        """终端类型改变时的处理"""
        self.terminal_type = "powershell" if index == 0 else "cmd"
        self.init_terminal()
    
    def on_ready_read_stdout(self):
        """读取标准输出"""
        output = self.process.readAllStandardOutput().data().decode('utf-8')
        self.output_text.insertPlainText(output)
        self.output_text.moveCursor(self.output_text.textCursor().End)
    
    def on_ready_read_stderr(self):
        """读取标准错误"""
        output = self.process.readAllStandardError().data().decode('utf-8')
        self.output_text.insertPlainText(output)
        self.output_text.moveCursor(self.output_text.textCursor().End)
    
    def on_state_changed(self, state):
        """进程状态改变时的处理"""
        if state == QProcess.Starting:
            self.output_text.append(f"启动 {self.terminal_type.upper()}...")
        elif state == QProcess.Running:
            self.output_text.append(f"{self.terminal_type.upper()} 已启动")
            self.output_text.moveCursor(self.output_text.textCursor().End)
        elif state == QProcess.NotRunning:
            self.output_text.append(f"{self.terminal_type.upper()} 已停止")
    
    def on_finished(self, exit_code, exit_status):
        """进程结束时的处理"""
        self.output_text.append(f"终端已退出，代码: {exit_code}")
    
    def on_mouse_press(self, event):
        """鼠标按下时的处理"""
        self.output_text.moveCursor(self.output_text.textCursor().End)
        QTextEdit.mousePressEvent(self.output_text, event)
    
    def on_key_press(self, event):
        """键盘按下时的处理"""
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            # 获取当前光标位置
            cursor = self.output_text.textCursor()
            cursor.movePosition(cursor.End)
            text = cursor.block().text()
            
            # 发送命令到进程
            if self.process and self.process.state() == QProcess.Running:
                command = text + '\n'
                self.process.write(command.encode('utf-8'))
        else:
            QTextEdit.keyPressEvent(self.output_text, event)


class IDEEditorTab(QWidget):
    """IDE编辑器标签页"""
    
    def __init__(self, file_path=None, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        self.parent = parent
        self.init_ui()
        
        if file_path:
            self.load_file(file_path)
    
    def init_ui(self):
        """初始化编辑器界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 从父窗口获取知识管理器实例
        knowledge_manager = None
        if self.parent and hasattr(self.parent, 'km'):
            knowledge_manager = self.parent.km
        
        # 创建代码编辑器
        self.code_editor = CodeEditorWidget(knowledge_manager)
        
        # 应用父窗口的设置
        if self.parent and hasattr(self.parent, 'is_dark_theme'):
            self.code_editor.apply_theme(self.parent.is_dark_theme)
        if self.parent and hasattr(self.parent, 'font_family') and hasattr(self.parent, 'font_size'):
            self.code_editor.apply_font(self.parent.font_family, self.parent.font_size)
        if self.parent and hasattr(self.parent, 'python_interpreter'):
            self.code_editor.set_python_interpreter(self.parent.python_interpreter)
            
        main_layout.addWidget(self.code_editor)
    
    def load_file(self, file_path):
        """加载文件内容"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            self.file_path = file_path
            self.code_editor.code_edit.setPlainText(content)
            
            # 根据文件扩展名设置语言
            _, ext = os.path.splitext(file_path)
            ext = ext.lower()[1:]  # 移除点号
            
            languages = {'py': 0, 'js': 1, 'html': 2, 'cpp': 3}
            if ext in languages:
                self.code_editor.language_combobox.setCurrentIndex(languages[ext])
                self.code_editor.language = ext
                self.code_editor.highlighter = self.code_editor.SyntaxHighlighter(
                    self.code_editor.code_edit.document(), ext, self.parent.is_dark_theme
                )
                
        except Exception as e:
            QMessageBox.warning(self, "错误", f"加载文件失败: {str(e)}")
    
    def save_file(self):
        """保存文件"""
        if not self.file_path:
            return self.save_file_as()
        
        try:
            content = self.code_editor.code_edit.toPlainText()
            with open(self.file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
        except Exception as e:
            QMessageBox.warning(self, "错误", f"保存文件失败: {str(e)}")
            return False
    
    def save_file_as(self):
        """另存为文件"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "另存为", ".", "All Files (*);;Python Files (*.py);;JavaScript Files (*.js);;HTML Files (*.html);;C++ Files (*.cpp)"
        )
        
        if file_path:
            self.file_path = file_path
            result = self.save_file()
            if result and self.parent:
                # 更新标签页标题
                self.parent.update_tab_title(self, os.path.basename(file_path))
            return result
        return False


class KnowBoxIDE(QMainWindow):
    """KnowBox独立IDE主窗口"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("KnowBox IDE")
        self.setGeometry(100, 100, 1200, 800)
        
        # 初始化配置
        self.config_dir = os.path.join(os.path.expanduser("~"), ".knowbox_ide")
        if not os.path.exists(self.config_dir):
            os.makedirs(self.config_dir)
        self.config_file = os.path.join(self.config_dir, "ide_config.json")
        self.load_config()
        
        # 初始化知识管理器
        self.data_dir = os.path.join(self.config_dir, "data")
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)
        self.km = KnowledgeManager(self.data_dir)
        
        # 初始化组件
        self.init_ui()
        
        # 应用主题和字体
        self.apply_theme(self.is_dark_theme)
        self.apply_font(self.font_family, self.font_size)
        
        # 应用解释器设置
        if hasattr(self, 'python_interpreter'):
            for i in range(self.central_widget.count()):
                editor_tab = self.central_widget.widget(i)
                if hasattr(editor_tab, 'code_editor'):
                    editor_tab.code_editor.set_python_interpreter(self.python_interpreter)
    
    def init_ui(self):
        """初始化IDE界面"""
        # 创建中心部件（标签页）
        self.central_widget = QTabWidget()
        self.central_widget.setTabsClosable(True)
        self.central_widget.tabCloseRequested.connect(self.close_tab)
        self.setCentralWidget(self.central_widget)
        
        # 创建新文件标签页
        self.new_file_tab()
        
        # 创建菜单栏
        self.create_menu_bar()
        
        # 创建工具栏
        self.create_tool_bar()
        
        # 创建状态栏
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.showMessage("就绪")
        
        # 创建文件浏览器
        self.file_browser = FileBrowser(self)
        self.file_browser.file_opened.connect(self.open_file)
        self.file_browser.folder_opened.connect(self.file_browser.set_directory)
        self.addDockWidget(Qt.LeftDockWidgetArea, self.file_browser)
        
        # 创建项目管理器
        self.project_manager = ProjectManager(self)
        self.project_manager.project_changed.connect(self.on_project_changed)
        self.addDockWidget(Qt.LeftDockWidgetArea, self.project_manager)
        
        # 创建终端
        self.terminal_dock = QDockWidget("终端", self)
        self.terminal_dock.setAllowedAreas(Qt.BottomDockWidgetArea)
        self.terminal_widget = TerminalWidget()
        self.terminal_dock.setWidget(self.terminal_widget)
        self.addDockWidget(Qt.BottomDockWidgetArea, self.terminal_dock)
    
    def create_menu_bar(self):
        """创建菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu("文件")
        
        # 新建文件
        new_file_action = QAction("新建文件", self)
        new_file_action.setShortcut("Ctrl+N")
        new_file_action.triggered.connect(self.new_file_tab)
        file_menu.addAction(new_file_action)
        
        # 打开文件
        open_file_action = QAction("打开文件", self)
        open_file_action.setShortcut("Ctrl+O")
        open_file_action.triggered.connect(self.open_file_dialog)
        file_menu.addAction(open_file_action)
        
        # 保存文件
        save_file_action = QAction("保存文件", self)
        save_file_action.setShortcut("Ctrl+S")
        save_file_action.triggered.connect(self.save_file)
        file_menu.addAction(save_file_action)
        
        # 另存为
        save_as_action = QAction("另存为", self)
        save_as_action.setShortcut("Ctrl+Shift+S")
        save_as_action.triggered.connect(self.save_file_as)
        file_menu.addAction(save_as_action)
        
        # 分隔线
        file_menu.addSeparator()
        
        # 退出
        exit_action = QAction("退出", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 编辑菜单
        edit_menu = menubar.addMenu("编辑")
        
        # 运行菜单
        run_menu = menubar.addMenu("运行")
        
        # 工具菜单
        tool_menu = menubar.addMenu("工具")
        
        # 设置Python解释器
        set_interpreter_action = QAction("设置Python解释器", self)
        set_interpreter_action.triggered.connect(self.set_python_interpreter)
        tool_menu.addAction(set_interpreter_action)
        
        # 视图菜单
        view_menu = menubar.addMenu("视图")
        
        # 主题切换
        self.theme_group = QActionGroup(self)
        self.theme_group.setExclusive(True)
        
        light_theme_action = QAction("浅色主题", self)
        light_theme_action.setCheckable(True)
        light_theme_action.setChecked(not self.is_dark_theme)
        light_theme_action.triggered.connect(lambda: self.toggle_theme(False))
        
        dark_theme_action = QAction("深色主题", self)
        dark_theme_action.setCheckable(True)
        dark_theme_action.setChecked(self.is_dark_theme)
        dark_theme_action.triggered.connect(lambda: self.toggle_theme(True))
        
        self.theme_group.addAction(light_theme_action)
        self.theme_group.addAction(dark_theme_action)
        
        view_menu.addMenu("主题").addActions([light_theme_action, dark_theme_action])
        
        # 设置字体
        set_font_action = QAction("设置字体", self)
        set_font_action.triggered.connect(self.set_font)
        view_menu.addAction(set_font_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu("帮助")
    
    def create_tool_bar(self):
        """创建工具栏"""
        toolbar = QToolBar("工具栏", self)
        self.addToolBar(toolbar)
        
        # 新建文件按钮
        new_file_action = QAction("新建", self)
        new_file_action.triggered.connect(self.new_file_tab)
        toolbar.addAction(new_file_action)
        
        # 打开文件按钮
        open_file_action = QAction("打开", self)
        open_file_action.triggered.connect(self.open_file_dialog)
        toolbar.addAction(open_file_action)
        
        # 保存文件按钮
        save_file_action = QAction("保存", self)
        save_file_action.triggered.connect(self.save_file)
        toolbar.addAction(save_file_action)
        
        # 运行按钮
        run_action = QAction("运行", self)
        run_action.triggered.connect(self.run_code)
        toolbar.addAction(run_action)
    
    def new_file_tab(self):
        """创建新文件标签页"""
        editor_tab = IDEEditorTab(parent=self)
        index = self.central_widget.addTab(editor_tab, "未命名")
        self.central_widget.setCurrentIndex(index)
    
    def open_file_dialog(self):
        """打开文件对话框"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "打开文件", ".", "All Files (*);;Python Files (*.py);;JavaScript Files (*.js);;HTML Files (*.html);;C++ Files (*.cpp)"
        )
        
        if file_path:
            self.open_file(file_path)
    
    def open_file(self, file_path):
        """打开文件"""
        # 检查文件是否已打开
        for i in range(self.central_widget.count()):
            editor_tab = self.central_widget.widget(i)
            if hasattr(editor_tab, 'file_path') and editor_tab.file_path == file_path:
                self.central_widget.setCurrentIndex(i)
                return
        
        # 创建新标签页并打开文件
        editor_tab = IDEEditorTab(file_path, parent=self)
        index = self.central_widget.addTab(editor_tab, os.path.basename(file_path))
        self.central_widget.setCurrentIndex(index)
    
    def close_tab(self, index):
        """关闭标签页"""
        editor_tab = self.central_widget.widget(index)
        
        # 检查是否需要保存
        if hasattr(editor_tab, 'code_editor'):
            if editor_tab.code_editor.code_edit.document().isModified():
                reply = QMessageBox.question(
                    self, "确认",
                    "文件已修改，是否保存？",
                    QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel
                )
                
                if reply == QMessageBox.Cancel:
                    return
                elif reply == QMessageBox.Yes:
                    if not editor_tab.save_file():
                        return
        
        self.central_widget.removeTab(index)
        
        # 如果没有标签页了，创建一个新的
        if self.central_widget.count() == 0:
            self.new_file_tab()
    
    def save_file(self):
        """保存当前文件"""
        current_tab = self.central_widget.currentWidget()
        if hasattr(current_tab, 'save_file'):
            return current_tab.save_file()
        return False
    
    def save_file_as(self):
        """当前文件另存为"""
        current_tab = self.central_widget.currentWidget()
        if hasattr(current_tab, 'save_file_as'):
            return current_tab.save_file_as()
        return False
    
    def run_code(self):
        """运行当前代码"""
        current_tab = self.central_widget.currentWidget()
        if hasattr(current_tab, 'code_editor'):
            current_tab.code_editor.run_code(self.python_interpreter)
    
    def update_tab_title(self, tab_widget, title):
        """更新标签页标题"""
        for i in range(self.central_widget.count()):
            if self.central_widget.widget(i) == tab_widget:
                self.central_widget.setTabText(i, title)
                break
    
    def load_config(self):
        """加载IDE配置"""
        # 默认配置
        self.is_dark_theme = False
        self.font_family = "Consolas"
        self.font_size = 10
        self.python_interpreter = sys.executable  # 默认使用当前Python解释器
        
        # 加载保存的配置
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    self.is_dark_theme = config.get("is_dark_theme", self.is_dark_theme)
                    self.font_family = config.get("font_family", self.font_family)
                    self.font_size = config.get("font_size", self.font_size)
                    self.python_interpreter = config.get("python_interpreter", self.python_interpreter)
            except Exception as e:
                print(f"加载配置失败: {str(e)}")
    
    def save_config(self):
        """保存IDE配置"""
        config = {
            "is_dark_theme": self.is_dark_theme,
            "font_family": self.font_family,
            "font_size": self.font_size,
            "python_interpreter": self.python_interpreter
        }
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存配置失败: {str(e)}")
    
    def apply_theme(self, is_dark_theme):
        """应用主题"""
        self.is_dark_theme = is_dark_theme
        
        # 设置应用程序样式
        if is_dark_theme:
            self.setStyleSheet(""".QWidget { background-color: #2D2D2D; color: #D4D4D4; }""")
        else:
            self.setStyleSheet("")
        
        # 应用到所有编辑器标签页
        for i in range(self.central_widget.count()):
            editor_tab = self.central_widget.widget(i)
            if hasattr(editor_tab, 'code_editor'):
                editor_tab.code_editor.apply_theme(is_dark_theme)
        
        # 应用到终端
        self.terminal_widget.output_text.setStyleSheet(
            "background-color: #1E1E1E; color: #D4D4D4;" if is_dark_theme 
            else "background-color: white; color: black;"
        )
    
    def apply_font(self, font_family, font_size):
        """应用字体"""
        self.font_family = font_family
        self.font_size = font_size
        
        # 应用到所有编辑器标签页
        for i in range(self.central_widget.count()):
            editor_tab = self.central_widget.widget(i)
            if hasattr(editor_tab, 'code_editor'):
                editor_tab.code_editor.apply_font(font_family, font_size)
        
        # 应用到终端
        self.terminal_widget.output_text.setFont(QFont(font_family, font_size))
    
    def toggle_theme(self, is_dark_theme):
        """切换主题"""
        self.apply_theme(is_dark_theme)
        self.save_config()
    
    def set_font(self):
        """设置字体"""
        font, ok = QFontDialog.getFont(
            QFont(self.font_family, self.font_size), self, "选择字体"
        )
        
        if ok:
            self.apply_font(font.family(), font.pointSize())
            self.save_config()
    
    def set_python_interpreter(self):
        """设置Python解释器路径"""
        interpreter_path, ok = QFileDialog.getOpenFileName(
            self, "选择Python解释器", os.path.dirname(self.python_interpreter), "Python解释器 (python.exe)"
        )
        
        if ok and os.path.exists(interpreter_path):
            # 验证解释器是否有效
            try:
                result = subprocess.run([interpreter_path, "--version"], 
                                        capture_output=True, text=True, timeout=2)
                if result.returncode == 0:
                    self.python_interpreter = interpreter_path
                    
                    # 应用到所有编辑器标签页
                    for i in range(self.central_widget.count()):
                        editor_tab = self.central_widget.widget(i)
                        if hasattr(editor_tab, 'code_editor'):
                            editor_tab.code_editor.set_python_interpreter(interpreter_path)
                    
                    self.save_config()
                    QMessageBox.information(self, "成功", f"Python解释器已设置为: {interpreter_path}")
                else:
                    QMessageBox.warning(self, "错误", "无效的Python解释器")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"验证Python解释器失败: {str(e)}")
    
    def on_project_changed(self, project_path):
        """项目变更时的处理"""
        self.file_browser.set_directory(project_path)
        self.statusBar.showMessage(f"项目已切换: {project_path}")


def run_ide():
    """运行KnowBox IDE"""
    import sys
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    app.setApplicationName("KnowBox IDE")
    
    ide = KnowBoxIDE()
    ide.show()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    run_ide()