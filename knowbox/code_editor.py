# -*- coding: utf-8 -*-

"""KnowBox代码编辑器模块 - 实现代码编辑、语法高亮、代码补全和运行功能"""

import sys
import os
import tempfile
import subprocess
import re
import inspect
import ast
from datetime import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit, 
    QPushButton, QComboBox, QTabWidget, QMessageBox, QSplitter,
    QCompleter, QMenu, QAction
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QColor, QTextCharFormat, QSyntaxHighlighter
from PyQt5.QtCore import QRegExp

from knowbox.ai_code_analyzer import AICodeAnalyzer, CodeAnalysisDialog


class CodeCompleter(QCompleter):
    """代码补全器类 - 提供代码补全功能"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.code_editor = parent
        self.language = 'py'
        self.builtin_functions = []
        self.user_functions = []
        self.imported_modules = {}
        self.setup_completion()
    
    def setup_completion(self):
        """设置代码补全"""
        # 获取Python内置函数和模块
        if self.language == 'py':
            self.builtin_functions = dir(__builtins__)
        
    def update_completer(self, code, cursor_pos):
        """更新代码补全内容"""
        # 提取当前行
        lines = code.split('\n')
        line_pos = 0
        current_line = ''
        
        for i, line in enumerate(lines):
            if line_pos + len(line) + 1 > cursor_pos:
                current_line = line
                col_pos = cursor_pos - line_pos
                break
            line_pos += len(line) + 1
        
        # 分析当前行的上下文
        if col_pos > 0:
            # 检查是否在字符串内
            in_string = False
            string_char = ''
            for i in range(col_pos):
                if current_line[i] in ['"', "'", '`'] and (i == 0 or current_line[i-1] != '\\'):
                    if in_string and current_line[i] == string_char:
                        in_string = False
                    else:
                        in_string = True
                        string_char = current_line[i]
            
            if not in_string:
                # 提取当前正在输入的单词
                word_start = col_pos
                while word_start > 0 and re.match(r'[a-zA-Z0-9_.]', current_line[word_start-1]):
                    word_start -= 1
                
                current_word = current_line[word_start:col_pos]
                
                # 生成补全列表
                completions = self.generate_completions(code, current_word)
                
                return completions
        
        return []
    
    def generate_completions(self, code, current_word):
        """生成补全列表"""
        completions = []
        
        # 如果是Python语言
        if self.language == 'py':
            # 分析代码，提取导入的模块和用户定义的函数/类
            try:
                # 尝试解析代码以获取导入的模块和用户定义的函数/类
                tree = ast.parse(code)
                self.analyze_code_ast(tree)
            except SyntaxError:
                pass
            
            # 添加内置函数
            for func in self.builtin_functions:
                if func.lower().startswith(current_word.lower()):
                    completions.append(func)
            
            # 添加用户定义的函数和类
            for func in self.user_functions:
                if func.lower().startswith(current_word.lower()):
                    completions.append(func)
            
            # 检查是否有点操作符（例如：module.function）
            if '.' in current_word:
                parts = current_word.split('.')
                module_name = parts[0]
                partial_name = '.'.join(parts[:-1])
                current_part = parts[-1]
                
                # 尝试获取模块的属性
                if module_name in sys.modules:
                    module = sys.modules[module_name]
                    try:
                        attrs = dir(module)
                        for attr in attrs:
                            if attr.startswith(current_part):
                                completions.append(f"{partial_name}.{attr}")
                    except:
                        pass
            
        return completions
    
    def analyze_code_ast(self, tree):
        """分析代码AST以提取信息"""
        self.user_functions = []
        
        for node in ast.walk(tree):
            # 提取用户定义的函数
            if isinstance(node, ast.FunctionDef):
                self.user_functions.append(node.name)
            
            # 提取用户定义的类
            elif isinstance(node, ast.ClassDef):
                self.user_functions.append(node.name)
            
            # 提取导入的模块
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    self.imported_modules[alias.asname or alias.name] = alias.name
            
            elif isinstance(node, ast.ImportFrom):
                module_name = node.module or ''
                for alias in node.names:
                    self.imported_modules[alias.asname or alias.name] = f"{module_name}.{alias.name}"


class CodeRunner(QThread):
    """代码运行线程类 - 在单独线程中执行代码以避免UI卡顿"""
    output_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(int)
    error_signal = pyqtSignal(str)
    
    def __init__(self, code, language, python_interpreter=None):
        super().__init__()
        self.code = code
        self.language = language
        self.process = None
        self.python_interpreter = python_interpreter or sys.executable
    
    def run(self):
        try:
            # 创建临时文件
            with tempfile.NamedTemporaryFile(suffix=f'.{self.language}', delete=False, mode='w', encoding='utf-8') as f:
                f.write(self.code)
                temp_file_path = f.name
            
            # 构建运行命令
            if self.language == 'py':
                cmd = [self.python_interpreter, temp_file_path]
            elif self.language == 'js':
                cmd = ['node', temp_file_path]
            elif self.language == 'html':
                # 对于HTML文件，我们可以打开它但不执行
                self.output_signal.emit(f'HTML file created at: {temp_file_path}')
                self.finished_signal.emit(0)
                return
            elif self.language == 'cpp':
                # 编译并运行C++代码
                exe_path = temp_file_path + '.exe'
                # 优先使用配置的MinGW路径
                gpp_path = os.path.join(os.environ.get('MINGW_PATH', ''), 'bin', 'g++')
                if not os.path.exists(gpp_path):
                    gpp_path = 'g++'  # 使用系统路径中的g++
                
                compile_cmd = [gpp_path, temp_file_path, '-o', exe_path]
                compile_result = subprocess.run(compile_cmd, capture_output=True, text=True, timeout=10)
                if compile_result.returncode != 0:
                    self.error_signal.emit(f'Compilation Error:\n{compile_result.stderr}')
                    self.finished_signal.emit(compile_result.returncode)
                    return
                cmd = [exe_path]
            else:
                self.error_signal.emit(f'Language not supported: {self.language}')
                self.finished_signal.emit(1)
                return
            
            # 执行代码
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # 读取输出
            while True:
                output = self.process.stdout.readline()
                if output == '' and self.process.poll() is not None:
                    break
                if output:
                    self.output_signal.emit(output.strip())
            
            # 读取错误输出
            stderr = self.process.stderr.read()
            if stderr:
                self.error_signal.emit(stderr.strip())
            
            # 发送完成信号
            self.finished_signal.emit(self.process.returncode)
            
        except Exception as e:
            self.error_signal.emit(str(e))
            self.finished_signal.emit(1)
        finally:
            # 清理临时文件
            try:
                if 'temp_file_path' in locals() and os.path.exists(temp_file_path):
                    os.remove(temp_file_path)
                if 'exe_path' in locals() and os.path.exists(exe_path):
                    os.remove(exe_path)
            except:
                pass
    
    def stop(self):
        """停止代码运行"""
        if self.process and self.process.poll() is None:
            try:
                self.process.terminate()
                self.process.wait(timeout=2)
            except:
                pass


class SyntaxHighlighter(QSyntaxHighlighter):
    """语法高亮类 - 为不同编程语言提供语法高亮支持"""
    
    def __init__(self, parent, language, is_dark_theme=True):
        super().__init__(parent)
        self.language = language
        self.is_dark_theme = is_dark_theme
        self.setup_rules()
    
    def setup_rules(self):
        """设置语法高亮规则"""
        # 根据语言设置不同的高亮规则
        self.highlighting_rules = []
        
        # 根据主题设置颜色
        if self.is_dark_theme:
            colors = {
                'keyword': '#FF79C6',  # 粉色
                'string': '#F1FA8C',   # 黄色
                'comment': '#6272A4',  # 灰色
                'number': '#BD93F9',   # 紫色
                'builtin': '#8BE9FD',  # 青色
                'tag': '#FF79C6',      # 粉色
                'attribute': '#8BE9FD' # 青色
            }
        else:
            colors = {
                'keyword': '#0000FF',  # 蓝色
                'string': '#008000',   # 绿色
                'comment': '#808080',  # 灰色
                'number': '#804000',   # 棕色
                'builtin': '#800080',  # 紫色
                'tag': '#0000FF',      # 蓝色
                'attribute': '#800080' # 紫色
            }
        
        # 关键词格式
        keyword_format = QTextCharFormat()
        keyword_format.setForeground(QColor(colors['keyword']))
        keyword_format.setFontWeight(QFont.Bold)
        
        # 字符串格式
        string_format = QTextCharFormat()
        string_format.setForeground(QColor(colors['string']))
        
        # 注释格式
        comment_format = QTextCharFormat()
        comment_format.setForeground(QColor(colors['comment']))
        
        # 数字格式
        number_format = QTextCharFormat()
        number_format.setForeground(QColor(colors['number']))
        
        # 内置函数格式
        builtin_format = QTextCharFormat()
        builtin_format.setForeground(QColor(colors['builtin']))
        
        # 根据语言设置不同的关键词
        if self.language == 'py':
            # Python关键词
            keywords = [
                'and', 'as', 'assert', 'break', 'class', 'continue', 'def',
                'del', 'elif', 'else', 'except', 'finally', 'for', 'from',
                'global', 'if', 'import', 'in', 'is', 'lambda', 'nonlocal',
                'not', 'or', 'pass', 'raise', 'return', 'try', 'while',
                'with', 'yield', 'True', 'False', 'None'
            ]
            
            # 添加关键词规则
            for keyword in keywords:
                pattern = QRegExp(r'\b' + keyword + r'\b')
                self.highlighting_rules.append((pattern, keyword_format))
            
            # 内置函数
            builtins = ['print', 'len', 'range', 'list', 'dict', 'set', 'tuple',
                       'str', 'int', 'float', 'bool', 'type', 'isinstance',
                       'open', 'input', 'abs', 'max', 'min', 'sum', 'sorted',
                       'reversed', 'enumerate', 'zip', 'map', 'filter']
            
            for builtin in builtins:
                pattern = QRegExp(r'\b' + builtin + r'\b')
                self.highlighting_rules.append((pattern, builtin_format))
            
            # 字符串规则
            string_patterns = [
                QRegExp(r'"[^"]*"'),  # 双引号字符串
                QRegExp(r'\'[^\']*\''),  # 单引号字符串
                QRegExp(r'"""[\s\S]*?"""'),  # 三双引号多行字符串
                QRegExp(r"\'\'\'[\s\S]*?\'\'\'")  # 三单引号多行字符串
            ]
            for pattern in string_patterns:
                pattern.setMinimal(True)
                self.highlighting_rules.append((pattern, string_format))
            
            # 注释规则
            comment_patterns = [
                QRegExp(r'#.*$')  # 单行注释
            ]
            for pattern in comment_patterns:
                self.highlighting_rules.append((pattern, comment_format))
        
        elif self.language == 'js':
            # JavaScript关键词
            keywords = [
                'break', 'case', 'catch', 'class', 'const', 'continue',
                'debugger', 'default', 'delete', 'do', 'else', 'export',
                'extends', 'finally', 'for', 'function', 'if', 'import',
                'in', 'instanceof', 'new', 'return', 'super', 'switch',
                'this', 'throw', 'try', 'typeof', 'var', 'void', 'while',
                'with', 'yield', 'let', 'static', 'enum', 'await',
                'implements', 'package', 'protected', 'interface', 'private',
                'public', 'true', 'false', 'null', 'undefined'
            ]
            
            # 添加关键词规则
            for keyword in keywords:
                pattern = QRegExp(r'\b' + keyword + r'\b')
                self.highlighting_rules.append((pattern, keyword_format))
            
            # 字符串规则
            string_patterns = [
                QRegExp(r'"[^"]*"'),  # 双引号字符串
                QRegExp(r'\'[^\']*\''),  # 单引号字符串
                QRegExp(r'`[^`]*`')  # 模板字符串
            ]
            for pattern in string_patterns:
                pattern.setMinimal(True)
                self.highlighting_rules.append((pattern, string_format))
            
            # 注释规则
            comment_patterns = [
                QRegExp(r'//.*$'),  # 单行注释
                QRegExp(r'/\*[\s\S]*?\*/')  # 多行注释
            ]
            for pattern in comment_patterns:
                pattern.setMinimal(True)
                self.highlighting_rules.append((pattern, comment_format))
        
        # 数字规则 (适用于大多数语言)
        number_pattern = QRegExp(r'\b\d+(\.\d+)?\b')
        self.highlighting_rules.append((number_pattern, number_format))
    
    def highlightBlock(self, text):
        """应用语法高亮规则到文本块"""
        for pattern, format in self.highlighting_rules:
            expression = QRegExp(pattern)
            index = expression.indexIn(text)
            while index >= 0:
                length = expression.matchedLength()
                self.setFormat(index, length, format)
                index = expression.indexIn(text, index + length)
    
    def set_theme(self, is_dark):
        """设置主题"""
        self.is_dark_theme = is_dark
        self.setup_rules()
        # 重新应用高亮
        self.rehighlight()
    
    def update_with_imports(self, imported_modules):
        """根据导入的模块更新语法高亮规则"""
        # 这里可以扩展以添加导入模块的函数和类的高亮
        pass


class CodeEditorWidget(QWidget):
    """代码编辑器组件类 - 实现代码编辑、语法高亮、代码补全和运行功能"""
    
    def __init__(self, knowledge_manager):
        super().__init__()
        self.km = knowledge_manager
        self.language = 'py'  # 默认Python语言
        self.current_file_id = None
        self.is_running = False
        self.code_runner = None
        self.is_dark_theme = True
        self.font_family = 'Consolas'
        self.font_size = 10
        self.python_interpreter = sys.executable
        self.init_ui()
    
    def init_ui(self):
        """初始化代码编辑器界面"""
        # 主布局
        self.main_layout = QVBoxLayout(self)
        
        # 顶部工具栏
        toolbar_layout = QHBoxLayout()
        
        # 语言选择器
        toolbar_layout.addWidget(QLabel('Language:'))
        self.language_combobox = QComboBox()
        self.language_combobox.addItems(['Python (.py)', 'JavaScript (.js)', 'HTML (.html)', 'C++ (.cpp)'])
        self.language_combobox.currentIndexChanged.connect(self.on_language_changed)
        toolbar_layout.addWidget(self.language_combobox)
        
        # 文件操作按钮
        self.save_btn = QPushButton('Save Code')
        self.save_btn.clicked.connect(self.save_code)
        toolbar_layout.addWidget(self.save_btn)
        
        # 运行按钮
        self.run_btn = QPushButton('Run Code')
        self.run_btn.clicked.connect(self.run_code)
        self.run_btn.setStyleSheet("background-color: #50FA7B; color: black;")
        toolbar_layout.addWidget(self.run_btn)
        
        # 停止按钮
        self.stop_btn = QPushButton('Stop')
        self.stop_btn.clicked.connect(self.stop_code)
        self.stop_btn.setEnabled(False)
        toolbar_layout.addWidget(self.stop_btn)
        
        # 分析代码按钮
        self.analyze_btn = QPushButton('Analyze Code')
        self.analyze_btn.clicked.connect(self.analyze_code)
        self.analyze_btn.setStyleSheet("background-color: #BD93F9; color: white;")
        toolbar_layout.addWidget(self.analyze_btn)
        
        # 填充空间
        toolbar_layout.addStretch()
        
        self.main_layout.addLayout(toolbar_layout)
        
        # 创建分割器
        self.splitter = QSplitter(Qt.Vertical)
        
        # 代码编辑器
        self.code_edit = QTextEdit()
        self.code_edit.setFont(QFont(self.font_family, self.font_size))
        self.code_edit.setTabStopWidth(40)  # 设置Tab宽度
        self.code_edit.setPlaceholderText('Write your code here...')
        self.code_edit.setStyleSheet("background-color: #1E1E1E; color: #D4D4D4;")
        
        # 捕获按键事件以实现代码补全
        self.code_edit.keyPressEvent = self.on_key_press
        
        # 添加语法高亮
        self.highlighter = SyntaxHighlighter(self.code_edit.document(), 'py')
        
        # 初始化代码补全器
        self.completer = CodeCompleter(self)
        
        # 输出窗口
        self.output_text = QTextEdit()
        self.output_text.setReadOnly(True)
        self.output_text.setFont(QFont(self.font_family, self.font_size))
        self.output_text.setPlaceholderText('Output will appear here...')
        self.output_text.setStyleSheet("background-color: #282A36; color: #F8F8F2;")
        
        # 添加到分割器
        self.splitter.addWidget(self.code_edit)
        self.splitter.addWidget(self.output_text)
        self.splitter.setSizes([400, 200])  # 设置初始大小比例
        
        self.main_layout.addWidget(self.splitter)
    
    def on_language_changed(self, index):
        """语言选择改变时的处理"""
        languages = ['py', 'js', 'html', 'cpp']
        self.language = languages[index]
        
        # 更新语法高亮
        self.highlighter = SyntaxHighlighter(self.code_edit.document(), self.language, self.is_dark_theme)
        
        # 更新代码补全器语言
        if hasattr(self, 'completer'):
            self.completer.language = self.language
    
    def run_code(self, interpreter_path=None):
        """运行代码"""
        if self.is_running:
            return
        
        code = self.code_edit.toPlainText()
        if not code.strip():
            QMessageBox.warning(self, 'Warning', 'Please write some code first!')
            return
        
        # 更新UI状态
        self.is_running = True
        self.run_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.output_text.clear()
        self.output_text.append('Running code...\n')
        
        # 使用传入的解释器路径，如果没有则使用默认的
        interpreter = interpreter_path if interpreter_path else self.python_interpreter
        
        # 创建代码运行线程
        self.code_runner = CodeRunner(code, self.language, interpreter)
        self.code_runner.output_signal.connect(self.append_output)
        self.code_runner.error_signal.connect(self.append_error)
        self.code_runner.finished_signal.connect(self.on_code_finished)
        self.code_runner.start()
    
    def on_key_press(self, event):
        """按键事件处理，实现代码补全"""
        # 处理Tab键用于补全
        if event.key() == Qt.Key_Tab:
            # 获取当前光标位置
            cursor = self.code_edit.textCursor()
            position = cursor.position()
            code = self.code_edit.toPlainText()
            
            # 获取补全列表
            completions = self.completer.update_completer(code, position)
            
            if completions:
                # 简单的补全逻辑，使用第一个匹配项
                current_word = self._get_current_word(code, position)
                completion = completions[0]
                
                # 插入补全
                cursor.movePosition(cursor.Left, cursor.KeepAnchor, len(current_word))
                cursor.insertText(completion)
                
                return
        
        # 其他按键事件交给默认处理
        QTextEdit.keyPressEvent(self.code_edit, event)
    
    def _get_current_word(self, code, position):
        """获取光标位置的当前单词"""
        # 找到当前行
        lines = code.split('\n')
        line_pos = 0
        current_line = ''
        col_pos = 0
        
        for i, line in enumerate(lines):
            if line_pos + len(line) + 1 > position:
                current_line = line
                col_pos = position - line_pos
                break
            line_pos += len(line) + 1
        
        # 找到单词的开始位置
        word_start = col_pos
        while word_start > 0 and re.match(r'[a-zA-Z0-9_.]', current_line[word_start-1]):
            word_start -= 1
        
        return current_line[word_start:col_pos]
    
    def apply_theme(self, is_dark):
        """应用主题"""
        self.is_dark_theme = is_dark
        
        if is_dark:
            # 暗色主题
            self.code_edit.setStyleSheet("background-color: #1E1E1E; color: #D4D4D4;")
            self.output_text.setStyleSheet("background-color: #282A36; color: #F8F8F2;")
        else:
            # 亮色主题
            self.code_edit.setStyleSheet("background-color: white; color: black;")
            self.output_text.setStyleSheet("background-color: #F8F8F8; color: black;")
        
        # 更新语法高亮主题
        self.highlighter.set_theme(is_dark)
    
    def apply_font(self, family, size):
        """应用字体"""
        self.font_family = family
        self.font_size = size
        font = QFont(family, size)
        
        self.code_edit.setFont(font)
        self.output_text.setFont(font)
    
    def set_python_interpreter(self, interpreter_path):
        """设置Python解释器路径"""
        if os.path.exists(interpreter_path):
            self.python_interpreter = interpreter_path
            return True
        return False
    
    def stop_code(self):
        """停止代码运行"""
        if self.is_running and self.code_runner:
            self.code_runner.stop()
            self.append_output('Code execution stopped.')
            self.on_code_finished(-1)
    
    def analyze_code(self):
        """分析当前代码"""
        code = self.code_edit.toPlainText()
        if not code.strip():
            QMessageBox.warning(self, 'Warning', 'Please write some code first!')
            return
        
        # 创建AI代码分析器
        analyzer = AICodeAnalyzer(self.km)
        
        # 分析代码
        self.append_output('Analyzing code...')
        
        try:
            # 获取分析结果
            analysis_results = analyzer.analyze_code(code, self.language)
            
            # 显示分析结果对话框
            dialog = CodeAnalysisDialog(self, analysis_results)
            dialog.exec_()
            
            self.append_output('Code analysis completed.')
        except Exception as e:
            self.append_error(f'Error during code analysis: {str(e)}')
            QMessageBox.critical(self, 'Error', f'Failed to analyze code: {str(e)}')
    
    def append_output(self, text):
        """添加输出到输出窗口"""
        self.output_text.append(text)
    
    def append_error(self, text):
        """添加错误信息到输出窗口"""
        current_color = self.output_text.textColor()
        self.output_text.setTextColor(QColor('#FF5555'))  # 红色
        self.output_text.append(text)
        self.output_text.setTextColor(current_color)  # 恢复颜色
    
    def on_code_finished(self, return_code):
        """代码运行完成时的处理"""
        self.is_running = False
        self.run_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        
        if return_code == 0:
            self.append_output('\nCode execution completed successfully.')
        elif return_code > 0:
            self.append_error(f'\nCode execution failed with return code {return_code}.')
    
    def save_code(self):
        """保存代码到笔记"""
        code = self.code_edit.toPlainText()
        if not code.strip():
            QMessageBox.warning(self, 'Warning', 'Nothing to save!')
            return
        
        # 生成默认标题
        default_title = f"Code Snippet ({self.language}) - {datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # 如果已有文件ID，更新笔记；否则创建新笔记
        if self.current_file_id:
            # 更新现有笔记
            self.km.update_note(self.current_file_id, content=code)
            QMessageBox.information(self, 'Success', 'Code saved successfully!')
        else:
            # 创建新笔记
            note_id = self.km.create_note(default_title, code, tags=['code', self.language])
            if note_id:
                self.current_file_id = note_id
                QMessageBox.information(self, 'Success', 'Code saved as new note!')
            else:
                QMessageBox.warning(self, 'Error', 'Failed to save code!')
    
    def load_code_from_note(self, note_id):
        """从笔记加载代码"""
        note = self.km.get_note(note_id)
        if note:
            self.current_file_id = note_id
            self.code_edit.setPlainText(note.get('content', ''))
            
            # 尝试从标签中获取语言
            if 'meta' in note and 'tags' in note['meta']:
                for tag in note['meta']['tags']:
                    if tag in ['py', 'js', 'html', 'cpp']:
                        languages = ['py', 'js', 'html', 'cpp']
                        index = languages.index(tag)
                        self.language_combobox.setCurrentIndex(index)
                        self.language = tag
                        self.highlighter = SyntaxHighlighter(self.code_edit.document(), tag)
                        break
            
            return True
        return False
    
    def clear(self):
        """清空代码编辑器"""
        self.code_edit.clear()
        self.output_text.clear()
        self.current_file_id = None