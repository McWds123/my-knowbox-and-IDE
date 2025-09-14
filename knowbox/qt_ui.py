# -*- coding: utf-8 -*-

"""KnowBox PyQt5 UI模块 - 实现图形用户界面"""

import sys
import os
from datetime import datetime
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout, 
    QHBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, 
    QListWidget, QListWidgetItem, QMessageBox, QFileDialog, 
    QInputDialog, QMenu, QAction, QTreeWidget, QTreeWidgetItem,
    QSplitter, QGroupBox, QFormLayout, QComboBox, QStatusBar
)
from knowbox.code_editor import CodeEditorWidget
from PyQt5.QtCore import Qt, QDateTime, QSortFilterProxyModel
from PyQt5.QtGui import QIcon, QFont, QColor


class KnowBoxQtUI(QMainWindow):
    """KnowBox的PyQt5图形用户界面类"""
    
    def __init__(self, knowledge_manager, ide_integration=None):
        super().__init__()
        self.km = knowledge_manager
        self.ide_integration = ide_integration
        self.current_note_id = None
        self.current_file_path = None  # 当前IDE中打开的文件路径
        self.init_ui()
        
    def init_ui(self):
        """初始化用户界面"""
        # 设置窗口属性
        self.setWindowTitle('KnowBox - 个人知识管理系统')
        self.resize(1000, 700)
        
        # 创建中心部件
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QVBoxLayout(self.central_widget)
        
        # 创建标签页
        self.tabs = QTabWidget()
        self.main_layout.addWidget(self.tabs)
        
        # 创建各功能标签页
        self.create_notes_tab()
        self.create_code_editor_tab()
        self.create_documents_tab()
        self.create_search_tab()
        self.create_statistics_tab()
        
        # 创建状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.update_status_bar()
        
        # 创建菜单
        self.create_menus()
        
        # 显示界面
        self.show()
    
    def create_menus(self):
        """创建菜单栏"""
        # 文件菜单
        file_menu = self.menuBar().addMenu('文件')
        
        # 导出笔记动作
        export_action = QAction('导出笔记', self)
        export_action.triggered.connect(self.export_notes_dialog)
        file_menu.addAction(export_action)
        
        # 退出动作
        exit_action = QAction('退出', self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 编辑菜单
        edit_menu = self.menuBar().addMenu('编辑')
        
        # 创建笔记动作
        new_note_action = QAction('新建笔记', self)
        new_note_action.triggered.connect(self.create_new_note)
        edit_menu.addAction(new_note_action)
        
        # 新建代码动作
        new_code_action = QAction('新建代码', self)
        new_code_action.triggered.connect(self.create_new_code)
        edit_menu.addAction(new_code_action)
        
        # 导入文档动作
        import_doc_action = QAction('导入文档', self)
        import_doc_action.triggered.connect(self.import_document_dialog)
        edit_menu.addAction(import_doc_action)
        
        # 帮助菜单
        help_menu = self.menuBar().addMenu('帮助')
        
        # 关于动作
        about_action = QAction('关于', self)
        about_action.triggered.connect(self.show_about_dialog)
        help_menu.addAction(about_action)
    
    def create_notes_tab(self):
        """创建笔记标签页"""
        # 创建笔记标签页
        notes_tab = QWidget()
        notes_tab_layout = QHBoxLayout(notes_tab)
        
        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        notes_tab_layout.addWidget(splitter)
        
        # 左侧面板 - 笔记列表和搜索
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        # 搜索框
        search_layout = QHBoxLayout()
        self.note_search_input = QLineEdit()
        self.note_search_input.setPlaceholderText('搜索笔记...')
        self.note_search_input.textChanged.connect(self.filter_notes)
        search_btn = QPushButton('搜索')
        search_btn.clicked.connect(self.search_notes)
        search_layout.addWidget(self.note_search_input)
        search_layout.addWidget(search_btn)
        left_layout.addLayout(search_layout)
        
        # 标签筛选
        tag_layout = QHBoxLayout()
        tag_layout.addWidget(QLabel('标签筛选:'))
        self.tag_combobox = QComboBox()
        self.tag_combobox.addItem('全部标签')
        self.tag_combobox.addItems(self.km.get_all_tags())
        self.tag_combobox.currentTextChanged.connect(self.filter_notes_by_tag)
        tag_layout.addWidget(self.tag_combobox)
        left_layout.addLayout(tag_layout)
        
        # 如果在IDE集成模式下，添加文件关联笔记区域
        if self.ide_integration:
            # 文件关联笔记区域
            file_notes_group = QGroupBox('当前文件关联笔记')
            file_notes_layout = QVBoxLayout(file_notes_group)
            
            # 当前文件显示
            self.current_file_label = QLabel('未选择文件')
            self.current_file_label.setWordWrap(True)
            file_notes_layout.addWidget(self.current_file_label)
            
            # 关联笔记列表
            self.file_notes_list = QListWidget()
            self.file_notes_list.setAlternatingRowColors(True)
            self.file_notes_list.itemClicked.connect(self.on_file_note_selected)
            self.file_notes_list.setMaximumHeight(100)
            file_notes_layout.addWidget(self.file_notes_list)
            
            # 关联笔记按钮
            file_notes_actions_layout = QHBoxLayout()
            self.set_current_file_btn = QPushButton('设置当前文件')
            self.set_current_file_btn.clicked.connect(self.set_current_file_dialog)
            self.new_file_note_btn = QPushButton('新建文件笔记')
            self.new_file_note_btn.clicked.connect(self.create_new_file_note)
            file_notes_actions_layout.addWidget(self.set_current_file_btn)
            file_notes_actions_layout.addWidget(self.new_file_note_btn)
            file_notes_layout.addLayout(file_notes_actions_layout)
            
            left_layout.addWidget(file_notes_group)
        
        # 笔记列表
        self.notes_list = QListWidget()
        self.notes_list.setAlternatingRowColors(True)
        self.notes_list.itemClicked.connect(self.on_note_selected)
        self.notes_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.notes_list.customContextMenuRequested.connect(self.show_note_context_menu)
        left_layout.addWidget(self.notes_list)
        
        # 新建笔记按钮
        self.new_note_btn = QPushButton('新建笔记')
        self.new_note_btn.clicked.connect(self.create_new_note)
        left_layout.addWidget(self.new_note_btn)
        
        # 右侧面板 - 笔记编辑区
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        # 笔记标题
        title_layout = QHBoxLayout()
        title_layout.addWidget(QLabel('标题:'))
        self.note_title_input = QLineEdit()
        self.note_title_input.editingFinished.connect(self.save_note_title)
        title_layout.addWidget(self.note_title_input)
        right_layout.addLayout(title_layout)
        
        # 笔记内容编辑区
        self.note_content_edit = QTextEdit()
        self.note_content_edit.textChanged.connect(self.on_note_content_changed)
        right_layout.addWidget(self.note_content_edit)
        
        # 笔记标签和操作
        note_actions_layout = QHBoxLayout()
        
        # 标签编辑
        self.tags_input = QLineEdit()
        self.tags_input.setPlaceholderText('标签 (用逗号分隔)')
        self.tags_input.editingFinished.connect(self.save_note_tags)
        note_actions_layout.addWidget(self.tags_input, 1)
        
        # 删除笔记按钮
        self.delete_note_btn = QPushButton('删除笔记')
        self.delete_note_btn.clicked.connect(self.delete_current_note)
        note_actions_layout.addWidget(self.delete_note_btn)
        
        right_layout.addLayout(note_actions_layout)
        
        # 添加到分割器
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([300, 700])  # 设置初始大小比例
        
        # 添加到标签页
        self.tabs.addTab(notes_tab, '笔记')
        
        # 加载笔记列表
        self.load_notes_list()
    
    def create_code_editor_tab(self):
        """创建代码编辑器标签页"""
        # 创建代码编辑器标签页
        code_tab = QWidget()
        code_tab_layout = QVBoxLayout(code_tab)
        
        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        code_tab_layout.addWidget(splitter)
        
        # 左侧面板 - 代码笔记列表
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        # 搜索框
        search_layout = QHBoxLayout()
        self.code_search_input = QLineEdit()
        self.code_search_input.setPlaceholderText('搜索代码笔记...')
        self.code_search_input.textChanged.connect(self.filter_code_notes)
        search_btn = QPushButton('搜索')
        search_btn.clicked.connect(self.search_code_notes)
        search_layout.addWidget(self.code_search_input)
        search_layout.addWidget(search_btn)
        left_layout.addLayout(search_layout)
        
        # 语言筛选
        lang_layout = QHBoxLayout()
        lang_layout.addWidget(QLabel('语言筛选:'))
        self.code_lang_combobox = QComboBox()
        self.code_lang_combobox.addItem('全部语言')
        self.code_lang_combobox.addItems(['py', 'js', 'html', 'cpp'])
        self.code_lang_combobox.currentTextChanged.connect(self.filter_code_notes_by_language)
        lang_layout.addWidget(self.code_lang_combobox)
        left_layout.addLayout(lang_layout)
        
        # 代码笔记列表
        self.code_notes_list = QListWidget()
        self.code_notes_list.setAlternatingRowColors(True)
        self.code_notes_list.itemClicked.connect(self.on_code_note_selected)
        self.code_notes_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.code_notes_list.customContextMenuRequested.connect(self.show_code_note_context_menu)
        left_layout.addWidget(self.code_notes_list)
        
        # 新建代码按钮
        self.new_code_btn = QPushButton('新建代码')
        self.new_code_btn.clicked.connect(self.create_new_code)
        left_layout.addWidget(self.new_code_btn)
        
        # 右侧面板 - 代码编辑器
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        # 创建代码编辑器组件
        self.code_editor = CodeEditorWidget(self.km)
        right_layout.addWidget(self.code_editor)
        
        # 加载代码笔记列表
        self.load_code_notes_list()
        
        # 添加到分割器
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([300, 700])  # 设置初始大小比例
        
        # 添加到标签页
        self.tabs.addTab(code_tab, '代码编辑器')
        
        # 加载代码笔记列表
        self.load_code_notes_list()
    
    def create_documents_tab(self):
        """创建文档标签页"""
        # 创建文档标签页
        docs_tab = QWidget()
        docs_tab_layout = QHBoxLayout(docs_tab)
        
        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        docs_tab_layout.addWidget(splitter)
        
        # 左侧面板 - 文档列表
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        # 文档列表
        self.docs_list = QListWidget()
        self.docs_list.setAlternatingRowColors(True)
        self.docs_list.itemClicked.connect(self.on_document_selected)
        left_layout.addWidget(self.docs_list)
        
        # 导入文档按钮
        import_doc_btn = QPushButton('导入文档')
        import_doc_btn.clicked.connect(self.import_document_dialog)
        left_layout.addWidget(import_doc_btn)
        
        # 右侧面板 - 文档详情
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        # 文档详情区域
        self.doc_detail_group = QGroupBox('文档详情')
        self.doc_detail_layout = QFormLayout(self.doc_detail_group)
        
        self.doc_title_label = QLabel('')
        self.doc_title_label.setWordWrap(True)
        self.doc_path_label = QLabel('')
        self.doc_path_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.doc_format_label = QLabel('')
        self.doc_date_label = QLabel('')
        self.doc_tags_label = QLabel('')
        
        self.doc_detail_layout.addRow('标题:', self.doc_title_label)
        self.doc_detail_layout.addRow('路径:', self.doc_path_label)
        self.doc_detail_layout.addRow('格式:', self.doc_format_label)
        self.doc_detail_layout.addRow('创建日期:', self.doc_date_label)
        self.doc_detail_layout.addRow('标签:', self.doc_tags_label)
        
        right_layout.addWidget(self.doc_detail_group)
        
        # 内容预览
        self.content_preview_group = QGroupBox('内容预览')
        self.content_preview_layout = QVBoxLayout(self.content_preview_group)
        
        self.content_preview_text = QTextEdit()
        self.content_preview_text.setReadOnly(True)
        self.content_preview_layout.addWidget(self.content_preview_text)
        
        right_layout.addWidget(self.content_preview_group)
        
        # 添加到分割器
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([300, 700])
        
        # 添加到标签页
        self.tabs.addTab(docs_tab, '文档')
        
        # 加载文档列表
        self.load_documents_list()
    
    def create_search_tab(self):
        """创建搜索标签页"""
        # 创建搜索标签页
        search_tab = QWidget()
        search_tab_layout = QVBoxLayout(search_tab)
        
        # 搜索区域
        search_layout = QHBoxLayout()
        self.global_search_input = QLineEdit()
        self.global_search_input.setPlaceholderText('输入关键词搜索...')
        self.global_search_input.returnPressed.connect(self.global_search)
        search_btn = QPushButton('全局搜索')
        search_btn.clicked.connect(self.global_search)
        search_layout.addWidget(self.global_search_input)
        search_layout.addWidget(search_btn)
        search_tab_layout.addLayout(search_layout)
        
        # 搜索结果列表
        self.search_results_list = QListWidget()
        self.search_results_list.setAlternatingRowColors(True)
        self.search_results_list.itemClicked.connect(self.on_search_result_selected)
        search_tab_layout.addWidget(self.search_results_list)
        
        # 添加到标签页
        self.tabs.addTab(search_tab, '搜索')
    
    def create_statistics_tab(self):
        """创建统计标签页"""
        # 创建统计标签页
        stats_tab = QWidget()
        stats_tab_layout = QVBoxLayout(stats_tab)
        
        # 总体统计
        overview_group = QGroupBox('总体统计')
        overview_layout = QHBoxLayout(overview_group)
        
        self.notes_count_label = QLabel('笔记数量: 0')
        self.code_notes_count_label = QLabel('代码笔记: 0')
        self.docs_count_label = QLabel('文档数量: 0')
        self.tags_count_label = QLabel('标签数量: 0')
        
        font = QFont()
        font.setPointSize(12)
        font.setBold(True)
        
        for label in [self.notes_count_label, self.code_notes_count_label, self.docs_count_label, self.tags_count_label]:
            label.setFont(font)
            overview_layout.addWidget(label, 1, Qt.AlignCenter)
        
        stats_tab_layout.addWidget(overview_group)
        
        # 标签分布
        tags_group = QGroupBox('标签分布')
        tags_layout = QVBoxLayout(tags_group)
        
        self.tags_tree = QTreeWidget()
        self.tags_tree.setHeaderLabels(['标签', '笔记数量'])
        tags_layout.addWidget(self.tags_tree)
        
        stats_tab_layout.addWidget(tags_group)
        
        # 最近笔记
        recent_group = QGroupBox('最近笔记')
        recent_layout = QVBoxLayout(recent_group)
        
        self.recent_notes_list = QListWidget()
        self.recent_notes_list.itemClicked.connect(self.on_recent_note_clicked)
        recent_layout.addWidget(self.recent_notes_list)
        
        stats_tab_layout.addWidget(recent_group)
        
        # 添加到标签页
        self.tabs.addTab(stats_tab, '统计')
        
        # 更新统计数据
        self.update_statistics()
    
    def load_notes_list(self):
        """加载笔记列表"""
        self.notes_list.clear()
        notes = self.km.list_notes()
        
        for note in notes:
            item = QListWidgetItem(note['title'])
            item.setData(Qt.UserRole, note['id'])
            self.notes_list.addItem(item)
    
    def load_documents_list(self):
        """加载文档列表"""
        self.docs_list.clear()
        docs = self.km.list_documents()
        
        for doc in docs:
            item = QListWidgetItem(doc['title'])
            item.setData(Qt.UserRole, doc)
            self.docs_list.addItem(item)
    
    def on_note_selected(self, item):
        """选择笔记时的处理"""
        note_id = item.data(Qt.UserRole)
        note = self.km.get_note(note_id)
        
        if note:
            self.current_note_id = note_id
            
            # 禁用信号处理以避免不必要的保存
            self.note_title_input.blockSignals(True)
            self.note_content_edit.blockSignals(True)
            self.tags_input.blockSignals(True)
            
            # 填充数据 - 使用get方法安全访问属性
            meta = note.get('meta', {})
            title = meta.get('title', 'Untitled')
            content = note.get('content', '')
            tags = meta.get('tags', [])
            
            self.note_title_input.setText(title)
            self.note_content_edit.setPlainText(content)
            self.tags_input.setText(', '.join(tags))
            
            # 重新启用信号处理
            self.note_title_input.blockSignals(False)
            self.note_content_edit.blockSignals(False)
            self.tags_input.blockSignals(False)
    
    def on_document_selected(self, item):
        """选择文档时的处理"""
        doc = item.data(Qt.UserRole)
        
        if doc:
            self.doc_title_label.setText(doc['title'])
            self.doc_path_label.setText(doc['path'])
            self.doc_format_label.setText(doc['format'].upper())
            self.doc_date_label.setText(doc['created_at'])
            self.doc_tags_label.setText(', '.join(doc['tags']) if doc['tags'] else '无')
            
            # 显示内容预览
            self.content_preview_text.setPlainText(doc.get('content_preview', '无预览内容'))
    
    def on_search_result_selected(self, item):
        """选择搜索结果时的处理"""
        data = item.data(Qt.UserRole)
        
        if data['type'] == 'note':
            # 切换到笔记标签页并选择该笔记
            self.tabs.setCurrentIndex(0)  # 笔记标签页的索引
            
            # 查找并选择对应的笔记项
            for i in range(self.notes_list.count()):
                list_item = self.notes_list.item(i)
                if list_item.data(Qt.UserRole) == data['id']:
                    self.notes_list.setCurrentItem(list_item)
                    self.on_note_selected(list_item)
                    break
        elif data['type'] == 'document':
            # 切换到文档标签页并选择该文档
            self.tabs.setCurrentIndex(1)  # 文档标签页的索引
    
    def on_note_content_changed(self):
        """笔记内容变化时的处理"""
        if self.current_note_id:
            content = self.note_content_edit.toPlainText()
            self.km.update_note(self.current_note_id, content=content)
            self.update_status_bar()
    
    def save_note_title(self):
        """保存笔记标题"""
        if self.current_note_id:
            title = self.note_title_input.text()
            self.km.update_note(self.current_note_id, title=title)
            
            # 更新笔记列表中的显示
            for i in range(self.notes_list.count()):
                item = self.notes_list.item(i)
                if item.data(Qt.UserRole) == self.current_note_id:
                    item.setText(title)
                    break
            
            self.update_status_bar()
    
    def save_note_tags(self):
        """保存笔记标签"""
        if self.current_note_id:
            tags_text = self.tags_input.text()
            tags = [tag.strip() for tag in tags_text.split(',')] if tags_text else []
            self.km.update_note(self.current_note_id, tags=tags)
            
            # 更新标签下拉框
            self.update_tag_combobox()
            self.update_status_bar()
    
    def create_new_note(self):
        """创建新笔记"""
        # 生成默认标题
        default_title = f"新笔记_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # 创建笔记
        note_id = self.km.create_note(default_title, "")
        
        if note_id:
            # 切换到笔记标签页
            self.tabs.setCurrentIndex(0)
            
            # 重新加载笔记列表
            self.load_notes_list()
            
            # 选择新创建的笔记
            for i in range(self.notes_list.count()):
                item = self.notes_list.item(i)
                if item.data(Qt.UserRole) == note_id:
                    self.notes_list.setCurrentItem(item)
                    self.on_note_selected(item)
                    break
            
            # 让内容编辑区获得焦点
            self.note_content_edit.setFocus()
            
            self.update_status_bar()
            self.update_statistics()
    
    def delete_current_note(self):
        """删除当前笔记"""
        if not self.current_note_id:
            return
        
        # 显示确认对话框
        reply = QMessageBox.question(self, '确认删除', 
                                     '确定要删除这条笔记吗？',
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            # 删除笔记
            if self.km.delete_note(self.current_note_id):
                # 清空编辑区
                self.note_title_input.clear()
                self.note_content_edit.clear()
                self.tags_input.clear()
                self.current_note_id = None
                
                # 重新加载笔记列表
                self.load_notes_list()
                
                # 更新状态
                self.update_status_bar()
                self.update_statistics()
                self.update_tag_combobox()
    
    def filter_notes(self):
        """根据关键词过滤笔记"""
        keyword = self.note_search_input.text().lower()
        
        for i in range(self.notes_list.count()):
            item = self.notes_list.item(i)
            item.setHidden(keyword not in item.text().lower())
    
    def filter_notes_by_tag(self, tag):
        """根据标签过滤笔记"""
        if tag == '全部标签':
            # 显示所有笔记
            for i in range(self.notes_list.count()):
                self.notes_list.item(i).setHidden(False)
        else:
            # 根据标签过滤
            notes = self.km.list_notes(tag)
            note_ids = [note['id'] for note in notes]
            
            for i in range(self.notes_list.count()):
                item = self.notes_list.item(i)
                item.setHidden(item.data(Qt.UserRole) not in note_ids)
    
    def search_notes(self):
        """搜索笔记"""
        keyword = self.note_search_input.text()
        if not keyword:
            return
        
        # 执行搜索
        results = self.km.search_notes(keyword)
        
        # 切换到搜索标签页并显示结果
        self.tabs.setCurrentIndex(2)  # 搜索标签页的索引
        self.display_search_results(results, 'note')
    
    def global_search(self):
        """全局搜索"""
        keyword = self.global_search_input.text()
        if not keyword:
            return
        
        # 搜索笔记
        note_results = self.km.search_notes(keyword)
        for note in note_results:
            note['search_type'] = 'note'
        
        # 搜索文档（根据标题和预览内容）
        doc_results = []
        for doc in self.km.list_documents():
            if (keyword.lower() in doc['title'].lower() or 
                keyword.lower() in doc.get('content_preview', '').lower()):
                doc['search_type'] = 'document'
                doc_results.append(doc)
        
        # 合并结果并排序（按创建时间倒序）
        all_results = note_results + doc_results
        all_results.sort(key=lambda x: x['created_at'], reverse=True)
        
        # 显示结果
        self.display_search_results(all_results)
    
    def display_search_results(self, results, result_type=None):
        """显示搜索结果"""
        self.search_results_list.clear()
        
        if not results:
            self.search_results_list.addItem('没有找到匹配的内容')
            return
        
        for item in results:
            if result_type is None or item.get('search_type', item['type']) == result_type:
                # 创建显示文本
                if item['type'] == 'note':
                    display_text = f"[笔记] {item['title']}"
                else:
                    display_text = f"[文档] {item['title']} ({item['format'].upper()})"
                
                list_item = QListWidgetItem(display_text)
                list_item.setData(Qt.UserRole, item)
                self.search_results_list.addItem(list_item)
    
    def import_document_dialog(self):
        """导入文档对话框"""
        # 设置文件过滤器
        file_filter = "所有支持的文件 (*.txt *.pdf *.docx);;文本文件 (*.txt);;PDF文件 (*.pdf);;Word文档 (*.docx)"
        
        # 打开文件选择对话框
        file_path, _ = QFileDialog.getOpenFileName(self, '导入文档', '', file_filter)
        
        if file_path:
            # 获取标题
            title, ok = QInputDialog.getText(self, '文档标题', '请输入文档标题 (留空使用文件名):')
            
            if ok:
                # 获取标签
                tags_text, ok = QInputDialog.getText(self, '文档标签', '请输入标签 (用逗号分隔，可选):')
                tags = [tag.strip() for tag in tags_text.split(',')] if tags_text else []
                
                # 导入文档
                doc_id = self.km.import_document(file_path, title if title else None, tags)
                
                if doc_id:
                    QMessageBox.information(self, '导入成功', '文档导入成功！')
                    
                    # 重新加载文档列表
                    self.load_documents_list()
                    
                    # 更新状态
                    self.update_status_bar()
                    self.update_statistics()
                    self.update_tag_combobox()
                else:
                    QMessageBox.warning(self, '导入失败', '文档导入失败！')
    
    def export_notes_dialog(self):
        """导出笔记对话框"""
        # 选择导出目录
        export_dir = QFileDialog.getExistingDirectory(self, '选择导出目录', '')
        
        if export_dir:
            # 导出笔记
            count = self.km.export_notes(export_dir)
            
            QMessageBox.information(self, '导出完成', f'成功导出 {count} 条笔记！')
    
    def update_statistics(self):
        """更新统计信息"""
        stats = self.km.get_statistics()
        
        # 计算代码笔记数量
        code_notes_count = 0
        for note in self.km.list_notes():
            if 'meta' in note and 'tags' in note['meta'] and 'code' in note['meta']['tags']:
                code_notes_count += 1
        
        # 更新总体统计
        self.notes_count_label.setText(f"笔记数量: {stats['total_notes']}")
        self.code_notes_count_label.setText(f"代码笔记: {code_notes_count}")
        self.docs_count_label.setText(f"文档数量: {stats['total_documents']}")
        self.tags_count_label.setText(f"标签数量: {stats['total_tags']}")
        
        # 更新标签分布
        self.tags_tree.clear()
        for tag, count in sorted(stats['notes_by_tag'].items(), key=lambda x: x[1], reverse=True):
            item = QTreeWidgetItem([tag, str(count)])
            self.tags_tree.addTopLevelItem(item)
        
        # 自动调整列宽
        self.tags_tree.resizeColumnToContents(0)
        self.tags_tree.resizeColumnToContents(1)
        
        # 更新最近笔记
        self.recent_notes_list.clear()
        for note in stats['recent_notes']:
            item = QListWidgetItem(note['title'])
            item.setData(Qt.UserRole, note['id'])
            self.recent_notes_list.addItem(item)
    
    def update_tag_combobox(self):
        """更新标签下拉框"""
        current_tag = self.tag_combobox.currentText()
        
        self.tag_combobox.clear()
        self.tag_combobox.addItem('全部标签')
        self.tag_combobox.addItems(self.km.get_all_tags())
        
        # 恢复之前选择的标签
        if current_tag and self.tag_combobox.findText(current_tag) >= 0:
            self.tag_combobox.setCurrentText(current_tag)
    
    def update_status_bar(self):
        """更新状态栏信息"""
        # 获取笔记数量和文档数量
        notes_count = len(self.km.list_notes())
        docs_count = len(self.km.list_documents())
        
        # 如果在IDE集成模式下，添加IDE相关信息
        if self.ide_integration:
            ide_info = f' | IDE: {self.ide_integration.current_ide}'
            project_info = f' | 项目: {os.path.basename(self.ide_integration.ide_workspace)}'
        else:
            ide_info = ''
            project_info = ''
        
        # 更新状态栏
        self.status_bar.showMessage(f'笔记: {notes_count} | 文档: {docs_count}{ide_info}{project_info}')
            
    def set_current_file_dialog(self):
        """设置当前文件对话框"""
        if not self.ide_integration:
            QMessageBox.warning(self, '警告', '未启用IDE集成模式')
            return
        
        # 打开文件选择对话框
        file_path, _ = QFileDialog.getOpenFileName(
            self, '选择当前文件', self.ide_integration.ide_workspace)
            
        if file_path:
            self.current_file_path = file_path
            self.current_file_label.setText(f'当前文件: {os.path.basename(file_path)}')
            
            # 加载与该文件关联的笔记
            self.load_file_notes()
            
    def load_file_notes(self):
        """加载与当前文件关联的笔记"""
        if not self.current_file_path or not self.ide_integration:
            return
        
        # 清空当前列表
        self.file_notes_list.clear()
        
        # 获取与当前文件关联的笔记
        file_notes = self.ide_integration.get_notes_for_file(self.current_file_path)
        
        # 添加到列表
        for note in file_notes:
            item = QListWidgetItem(note['title'])
            item.setData(Qt.UserRole, note['id'])
            self.file_notes_list.addItem(item)
            
    def create_new_file_note(self):
        """创建与当前文件关联的新笔记"""
        if not self.current_file_path or not self.ide_integration:
            QMessageBox.warning(self, '警告', '请先设置当前文件')
            return
        
        # 获取文件名作为默认标题
        file_name = os.path.basename(self.current_file_path)
        default_title = f'关于 {file_name} 的笔记'
        
        # 获取用户输入的标题
        title, ok = QInputDialog.getText(self, '新建文件笔记', '请输入笔记标题:', 
                                        text=default_title)
        
        if ok and title:
            # 创建笔记内容编辑器
            from PyQt5.QtWidgets import QTextEdit, QDialog, QVBoxLayout, QPushButton
            
            dialog = QDialog(self)
            dialog.setWindowTitle('编辑笔记内容')
            dialog.resize(600, 400)
            
            layout = QVBoxLayout(dialog)
            
            # 创建文本编辑框
            content_edit = QTextEdit()
            content_edit.setPlaceholderText('请输入笔记内容...')
            layout.addWidget(content_edit)
            
            # 创建按钮
            button_layout = QHBoxLayout()
            save_btn = QPushButton('保存')
            cancel_btn = QPushButton('取消')
            button_layout.addWidget(save_btn)
            button_layout.addWidget(cancel_btn)
            layout.addLayout(button_layout)
            
            # 连接信号
            save_btn.clicked.connect(dialog.accept)
            cancel_btn.clicked.connect(dialog.reject)
            
            # 显示对话框
            if dialog.exec_() == QDialog.Accepted:
                content = content_edit.toPlainText()
                
                # 使用IDE集成创建关联笔记
                note_id = self.ide_integration.create_project_note(
                    title, content, related_file=self.current_file_path)
                
                if note_id:
                    QMessageBox.information(self, '成功', '文件关联笔记创建成功')
                    # 刷新文件笔记列表
                    self.load_file_notes()
                    # 刷新所有笔记列表
                    self.load_notes_list()
                    
    def on_file_note_selected(self, item):
        """当选择文件关联笔记时的处理"""
        note_id = item.data(Qt.UserRole)
        if note_id:
            # 加载笔记内容
            note = self.km.get_note(note_id)
            if note:
                self.current_note_id = note_id
                self.note_title_input.setText(note['meta']['title'])
                self.note_content_edit.setPlainText(note['content'])
                self.tags_input.setText(', '.join(note['meta']['tags']))
    
    def show_note_context_menu(self, position):
        """显示笔记右键菜单"""
        item = self.notes_list.itemAt(position)
        if item:
            menu = QMenu()
            
            # 编辑笔记动作
            edit_action = QAction('编辑笔记', self)
            edit_action.triggered.connect(lambda: self.on_note_selected(item))
            menu.addAction(edit_action)
            
            # 删除笔记动作
            delete_action = QAction('删除笔记', self)
            delete_action.triggered.connect(lambda: self.delete_note_from_context(item))
            menu.addAction(delete_action)
            
            # 显示菜单
            menu.exec_(self.notes_list.mapToGlobal(position))
    
    def delete_note_from_context(self, item):
        """从右键菜单删除笔记"""
        note_id = item.data(Qt.UserRole)
        
        # 显示确认对话框
        reply = QMessageBox.question(self, '确认删除', 
                                     '确定要删除这条笔记吗？',
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            # 删除笔记
            if self.km.delete_note(note_id):
                # 如果删除的是当前编辑的笔记，清空编辑区
                if self.current_note_id == note_id:
                    self.note_title_input.clear()
                    self.note_content_edit.clear()
                    self.tags_input.clear()
                    self.current_note_id = None
                
                # 重新加载笔记列表
                self.load_notes_list()
                
                # 更新状态
                self.update_status_bar()
                self.update_statistics()
                self.update_tag_combobox()
    
    def on_recent_note_clicked(self, item):
        """点击最近笔记时的处理"""
        note_id = item.data(Qt.UserRole)
        
        # 切换到笔记标签页
        self.tabs.setCurrentIndex(0)  # 笔记标签页的索引
        
        # 查找并选择对应的笔记项
        for i in range(self.notes_list.count()):
            list_item = self.notes_list.item(i)
            if list_item.data(Qt.UserRole) == note_id:
                self.notes_list.setCurrentItem(list_item)
                self.on_note_selected(list_item)
                break
    
    def load_code_notes_list(self):
        """加载代码笔记列表"""
        self.code_notes_list.clear()
        # 获取所有带有'code'标签的笔记
        for note_id, meta in self.km.metadata.items():
            if meta['type'] == 'note' and 'code' in meta['tags']:
                # 获取语言标签
                lang = 'unknown'
                for tag in meta['tags']:
                    if tag in ['py', 'js', 'html', 'cpp']:
                        lang = tag
                        break
                
                # 创建列表项，显示标题和语言
                display_text = f"{meta['title']} [{lang}]"
                item = QListWidgetItem(display_text)
                item.setData(Qt.UserRole, note_id)
                self.code_notes_list.addItem(item)
    
    def on_code_note_selected(self, item):
        """选择代码笔记时的处理"""
        note_id = item.data(Qt.UserRole)
        
        # 加载代码到编辑器
        self.code_editor.load_code_from_note(note_id)
    
    def create_new_code(self):
        """创建新的代码笔记"""
        # 切换到代码编辑器标签页
        self.tabs.setCurrentIndex(1)  # 代码编辑器标签页的索引
        
        # 清空编辑器
        self.code_editor.clear()
        
        # 让代码编辑器获得焦点
        self.code_editor.code_edit.setFocus()
    
    def filter_code_notes(self):
        """根据关键词过滤代码笔记"""
        keyword = self.code_search_input.text().lower()
        
        for i in range(self.code_notes_list.count()):
            item = self.code_notes_list.item(i)
            item.setHidden(keyword not in item.text().lower())
    
    def filter_code_notes_by_language(self, language):
        """根据语言过滤代码笔记"""
        if language == '全部语言':
            # 显示所有代码笔记
            for i in range(self.code_notes_list.count()):
                self.code_notes_list.item(i).setHidden(False)
        else:
            # 根据语言过滤
            for i in range(self.code_notes_list.count()):
                item = self.code_notes_list.item(i)
                # 检查列表项文本是否包含语言标记
                item.setHidden(f"[{language}]" not in item.text())
    
    def search_code_notes(self):
        """搜索代码笔记"""
        keyword = self.code_search_input.text()
        if not keyword:
            return
        
        # 执行搜索
        results = self.km.search_notes(keyword)
        # 过滤出代码笔记
        code_results = [note for note in results if 'code' in note.get('tags', [])]
        
        # 切换到搜索标签页并显示结果
        self.tabs.setCurrentIndex(3)  # 搜索标签页的索引
        self.display_search_results(code_results, 'note')
    
    def show_code_note_context_menu(self, position):
        """显示代码笔记右键菜单"""
        item = self.code_notes_list.itemAt(position)
        if item:
            menu = QMenu()
            
            # 编辑代码动作
            edit_action = QAction('编辑代码', self)
            edit_action.triggered.connect(lambda: self.on_code_note_selected(item))
            menu.addAction(edit_action)
            
            # 删除代码笔记动作
            delete_action = QAction('删除代码笔记', self)
            delete_action.triggered.connect(lambda: self.delete_code_note_from_context(item))
            menu.addAction(delete_action)
            
            # 显示菜单
            menu.exec_(self.code_notes_list.mapToGlobal(position))
    
    def delete_code_note_from_context(self, item):
        """从右键菜单删除代码笔记"""
        note_id = item.data(Qt.UserRole)
        
        # 显示确认对话框
        reply = QMessageBox.question(self, '确认删除', 
                                     '确定要删除这条代码笔记吗？',
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            # 删除笔记
            if self.km.delete_note(note_id):
                # 重新加载代码笔记列表
                self.load_code_notes_list()
                
                # 更新状态
                self.update_status_bar()
                self.update_statistics()
    
    def show_about_dialog(self):
        """显示关于对话框"""
        QMessageBox.about(self, '关于KnowBox', 
                          'KnowBox - 个人知识管理系统\n\n' 
                          '版本: 1.0.0\n' 
                          '一个简单易用的个人知识管理工具\n' 
                          '支持笔记管理、文档导入、搜索等功能')
    
    def closeEvent(self, event):
        """窗口关闭事件"""
        # 可以在这里添加保存确认等逻辑
        event.accept()