#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""KnowBox UI模块 - 实现用户界面"""

import os
import time
from datetime import datetime


class SimpleUI:
    """简单的命令行界面类"""
    
    def __init__(self, knowledge_manager):
        """初始化UI界面"""
        self.km = knowledge_manager
        
    def clear_screen(self):
        """清屏函数"""
        # 根据操作系统类型选择清屏命令
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def display_menu(self):
        """显示主菜单"""
        print("===== 主菜单 =====")
        print("1. 创建新笔记")
        print("2. 查看笔记列表")
        print("3. 搜索笔记")
        print("4. 管理标签")
        print("5. 导入文档")
        print("6. 查看文档列表")
        print("7. 导出笔记")
        print("8. 系统统计")
        print("9. 退出程序")
        print("================")
    
    def get_user_input(self, prompt, default=None):
        """获取用户输入"""
        user_input = input(prompt)
        if not user_input and default is not None:
            return default
        return user_input
    
    def display_note_detail(self, note):
        """显示笔记详情"""
        self.clear_screen()
        print(f"标题: {note['meta']['title']}")
        print(f"创建时间: {note['meta']['created_at']}")
        if note['meta']['created_at'] != note['meta']['updated_at']:
            print(f"更新时间: {note['meta']['updated_at']}")
        if note['meta']['tags']:
            print(f"标签: {', '.join(note['meta']['tags'])}")
        print("\n" + "="*50 + "\n")
        print(note['content'])
        print("\n" + "="*50)
        input("按Enter键返回...")
    
    def display_document_detail(self, document):
        """显示文档详情"""
        self.clear_screen()
        print(f"标题: {document['title']}")
        print(f"文件路径: {document['path']}")
        print(f"文件格式: {document['format'].upper()}")
        print(f"原始文件: {document['original_path']}")
        print(f"创建时间: {document['created_at']}")
        if document['tags']:
            print(f"标签: {', '.join(document['tags'])}")
        
        if document.get('content_preview'):
            print("\n" + "="*50 + "\n")
            print("内容预览:")
            print(document['content_preview'])
            if len(document['content_preview']) >= 500:
                print("\n... (内容过长，显示预览部分)")
            print("\n" + "="*50)
        
        input("按Enter键返回...")
    
    def create_note_menu(self):
        """创建新笔记菜单"""
        self.clear_screen()
        print("===== 创建新笔记 =====")
        
        title = self.get_user_input("请输入笔记标题: ")
        if not title:
            print("标题不能为空！")
            time.sleep(1)
            return
        
        print("请输入笔记内容 (输入单独一行的':q'结束):")
        lines = []
        while True:
            line = input()
            if line == ':q':
                break
            lines.append(line)
        content = '\n'.join(lines)
        
        tags_input = self.get_user_input("请输入标签 (用逗号分隔，可选): ")
        tags = [tag.strip() for tag in tags_input.split(',')] if tags_input else []
        
        # 创建笔记
        note_id = self.km.create_note(title, content, tags)
        if note_id:
            print(f"笔记创建成功！ID: {note_id}")
        else:
            print("笔记创建失败！")
        
        time.sleep(1)
    
    def list_notes_menu(self, tag=None):
        """列出笔记菜单"""
        self.clear_screen()
        print("===== 笔记列表 =====")
        if tag:
            print(f"当前筛选标签: {tag}")
            print("(按 'c' 清除筛选)")
        print()
        
        # 获取笔记列表
        notes = self.km.list_notes(tag)
        
        if not notes:
            print("暂无笔记。")
            input("按Enter键返回...")
            return
        
        # 显示笔记列表
        for i, note in enumerate(notes):
            print(f"{i+1}. {note['title']}")
            print(f"   创建时间: {note['created_at']}")
            if note['tags']:
                print(f"   标签: {', '.join(note['tags'])}")
            print()
        
        # 显示操作提示
        print("请输入笔记编号查看详情，或输入命令:")
        print("'n' - 新建笔记 | 's' - 搜索笔记 | 't' - 按标签筛选 | 'm' - 返回主菜单")
        
        choice = self.get_user_input("请选择: ")
        
        if choice.lower() == 'm':
            return
        elif choice.lower() == 'n':
            self.create_note_menu()
            self.list_notes_menu(tag)
        elif choice.lower() == 's':
            self.search_notes_menu()
        elif choice.lower() == 't':
            self.tag_filter_menu()
        elif choice.lower() == 'c' and tag:
            self.list_notes_menu()
        else:
            try:
                index = int(choice) - 1
                if 0 <= index < len(notes):
                    note_id = notes[index]['id']
                    note = self.km.get_note(note_id)
                    if note:
                        self.display_note_detail(note)
                        self.note_detail_menu(note_id)
            except ValueError:
                pass
            
            self.list_notes_menu(tag)
    
    def note_detail_menu(self, note_id):
        """笔记详情菜单"""
        while True:
            self.clear_screen()
            note = self.km.get_note(note_id)
            if not note:
                print("笔记不存在或已被删除。")
                time.sleep(1)
                return
            
            self.display_note_detail(note)
            
            print("请选择操作:")
            print("1. 编辑笔记")
            print("2. 删除笔记")
            print("3. 添加标签")
            print("4. 移除标签")
            print("5. 返回列表")
            
            choice = self.get_user_input("请选择: ")
            
            if choice == '1':
                self.edit_note_menu(note_id)
            elif choice == '2':
                if self.get_user_input("确定要删除这条笔记吗？(y/n): ").lower() == 'y':
                    if self.km.delete_note(note_id):
                        print("笔记已删除。")
                    else:
                        print("删除失败。")
                    time.sleep(1)
                    return
            elif choice == '3':
                tag = self.get_user_input("请输入要添加的标签: ").strip()
                if tag:
                    if self.km.add_tag(note_id, tag):
                        print("标签已添加。")
                    else:
                        print("添加失败。")
                    time.sleep(1)
            elif choice == '4':
                self.remove_tag_menu(note_id)
            elif choice == '5':
                return
    
    def edit_note_menu(self, note_id):
        """编辑笔记菜单"""
        note = self.km.get_note(note_id)
        if not note:
            print("笔记不存在。")
            time.sleep(1)
            return
        
        self.clear_screen()
        print("===== 编辑笔记 =====")
        print(f"当前标题: {note['meta']['title']}")
        
        title = self.get_user_input("请输入新标题 (按Enter保持不变): ", note['meta']['title'])
        
        print("请输入新内容 (按Enter保持不变，或输入新内容，输入单独一行的':q'结束):")
        print("(提示: 输入任何字符将替换原有内容)")
        
        # 检查用户是否想要编辑内容
        first_line = input()
        if first_line == ':q':
            content = note['content']
        else:
            lines = [first_line]
            while True:
                line = input()
                if line == ':q':
                    break
                lines.append(line)
            content = '\n'.join(lines)
        
        # 更新笔记
        if self.km.update_note(note_id, title, content):
            print("笔记已更新。")
        else:
            print("更新失败。")
        
        time.sleep(1)
    
    def search_notes_menu(self):
        """搜索笔记菜单"""
        self.clear_screen()
        print("===== 搜索笔记 =====")
        
        keyword = self.get_user_input("请输入搜索关键词: ")
        if not keyword:
            print("关键词不能为空！")
            time.sleep(1)
            return
        
        # 搜索笔记
        results = self.km.search_notes(keyword)
        
        if not results:
            print(f"没有找到包含 '{keyword}' 的笔记。")
            input("按Enter键返回...")
            return
        
        # 显示搜索结果
        print(f"找到 {len(results)} 条结果:\n")
        for i, note in enumerate(results):
            print(f"{i+1}. {note['title']}")
            print(f"   创建时间: {note['created_at']}")
            if note['tags']:
                print(f"   标签: {', '.join(note['tags'])}")
            print()
        
        # 查看搜索结果
        choice = self.get_user_input("请输入编号查看详情，或按Enter返回: ")
        
        try:
            index = int(choice) - 1
            if 0 <= index < len(results):
                note_id = results[index]['id']
                note = self.km.get_note(note_id)
                if note:
                    self.display_note_detail(note)
                    self.note_detail_menu(note_id)
        except ValueError:
            pass
    
    def import_document_menu(self):
        """导入文档菜单"""
        self.clear_screen()
        print("===== 导入文档 =====")
        print("支持的格式: TXT, PDF, DOCX (部分功能需要安装额外依赖)")
        print()
        
        file_path = self.get_user_input("请输入文件路径: ")
        if not file_path:
            print("文件路径不能为空！")
            time.sleep(1)
            return
        
        # 转换相对路径为绝对路径（如果需要）
        if not os.path.isabs(file_path):
            file_path = os.path.abspath(file_path)
        
        title = self.get_user_input("请输入文档标题 (留空使用文件名): ")
        
        tags_input = self.get_user_input("请输入标签 (用逗号分隔，可选): ")
        tags = [tag.strip() for tag in tags_input.split(',')] if tags_input else []
        
        # 导入文档
        doc_id = self.km.import_document(file_path, title, tags)
        if doc_id:
            print(f"文档导入成功！ID: {doc_id}")
        else:
            print("文档导入失败！")
        
        time.sleep(2)
    
    def list_documents_menu(self, tag=None):
        """列出文档菜单"""
        self.clear_screen()
        print("===== 文档列表 =====")
        if tag:
            print(f"当前筛选标签: {tag}")
            print("(按 'c' 清除筛选)")
        print()
        
        # 获取文档列表
        docs = self.km.list_documents(tag)
        
        if not docs:
            print("暂无文档。")
            input("按Enter键返回...")
            return
        
        # 显示文档列表
        for i, doc in enumerate(docs):
            print(f"{i+1}. {doc['title']}")
            print(f"   格式: {doc['format'].upper()} | 创建时间: {doc['created_at']}")
            if doc['tags']:
                print(f"   标签: {', '.join(doc['tags'])}")
            print()
        
        # 显示操作提示
        print("请输入文档编号查看详情，或输入命令:")
        print("'i' - 导入文档 | 't' - 按标签筛选 | 'm' - 返回主菜单")
        
        choice = self.get_user_input("请选择: ")
        
        if choice.lower() == 'm':
            return
        elif choice.lower() == 'i':
            self.import_document_menu()
            self.list_documents_menu(tag)
        elif choice.lower() == 't':
            self.tag_filter_menu_for_docs()
        elif choice.lower() == 'c' and tag:
            self.list_documents_menu()
        else:
            try:
                index = int(choice) - 1
                if 0 <= index < len(docs):
                    self.display_document_detail(docs[index])
            except ValueError:
                pass
            
            self.list_documents_menu(tag)
    
    def tag_filter_menu_for_docs(self):
        """文档标签筛选菜单"""
        self.clear_screen()
        print("===== 按标签筛选文档 =====")
        
        tags = self.km.get_all_tags()
        
        if not tags:
            print("暂无标签。")
            input("按Enter键返回...")
            return
        
        # 显示所有标签
        print("可用标签:\n")
        for i, tag in enumerate(tags):
            print(f"{i+1}. {tag}")
        
        print("\n请输入标签编号进行筛选，或按Enter返回。")
        
        choice = self.get_user_input("请选择: ")
        
        try:
            index = int(choice) - 1
            if 0 <= index < len(tags):
                self.list_documents_menu(tags[index])
        except ValueError:
            pass
    
    def export_notes_menu(self):
        """导出笔记菜单"""
        self.clear_screen()
        print("===== 导出笔记 =====")
        
        # 获取当前时间作为默认导出目录名
        default_dir = f"notes_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        export_dir = self.get_user_input(f"请输入导出目录 (默认: {default_dir}): ", default_dir)
        
        # 转换为绝对路径
        if not os.path.isabs(export_dir):
            export_dir = os.path.abspath(export_dir)
        
        print(f"\n将导出笔记到: {export_dir}")
        if self.get_user_input("确定要导出所有笔记吗？(y/n): ").lower() != 'y':
            return
        
        # 导出笔记
        count = self.km.export_notes(export_dir)
        print(f"\n成功导出 {count} 条笔记！")
        input("按Enter键返回主菜单...")
    
    def show_statistics_menu(self):
        """显示系统统计信息"""
        self.clear_screen()
        print("===== 系统统计信息 =====")
        
        # 获取统计数据
        stats = self.km.get_statistics()
        
        print(f"笔记总数: {stats['total_notes']}")
        print(f"文档总数: {stats['total_documents']}")
        print(f"标签总数: {stats['total_tags']}")
        
        if stats['notes_by_tag']:
            print("\n笔记标签分布:")
            for tag, count in sorted(stats['notes_by_tag'].items()):
                print(f"  {tag}: {count} 条笔记")
        
        if stats['recent_notes']:
            print("\n最近的5条笔记:")
            for i, note in enumerate(stats['recent_notes']):
                print(f"  {i+1}. {note['title']}")
        
        input("\n按Enter键返回主菜单...")
    
    def manage_tags_menu(self):
        """管理标签菜单"""
        self.clear_screen()
        print("===== 标签管理 =====")
        
        tags = self.km.get_all_tags()
        
        if not tags:
            print("暂无标签。")
            input("按Enter键返回...")
            return
        
        # 显示所有标签
        print("所有标签:\n")
        for i, tag in enumerate(tags):
            print(f"{i+1}. {tag}")
        
        print("\n请输入标签编号查看相关笔记，或按Enter返回主菜单。")
        
        choice = self.get_user_input("请选择: ")
        
        try:
            index = int(choice) - 1
            if 0 <= index < len(tags):
                self.list_notes_menu(tags[index])
        except ValueError:
            pass
    
    def tag_filter_menu(self):
        """标签筛选菜单"""
        self.clear_screen()
        print("===== 按标签筛选 =====")
        
        tags = self.km.get_all_tags()
        
        if not tags:
            print("暂无标签。")
            input("按Enter键返回...")
            return
        
        # 显示所有标签
        print("可用标签:\n")
        for i, tag in enumerate(tags):
            print(f"{i+1}. {tag}")
        
        print("\n请输入标签编号进行筛选，或按Enter返回。")
        
        choice = self.get_user_input("请选择: ")
        
        try:
            index = int(choice) - 1
            if 0 <= index < len(tags):
                self.list_notes_menu(tags[index])
        except ValueError:
            pass
    
    def remove_tag_menu(self, note_id):
        """移除标签菜单"""
        note = self.km.get_note(note_id)
        if not note or not note['meta']['tags']:
            print("该笔记没有标签。")
            time.sleep(1)
            return
        
        self.clear_screen()
        print("===== 移除标签 =====")
        print(f"笔记标题: {note['meta']['title']}")
        print("当前标签:\n")
        
        # 显示当前标签
        for i, tag in enumerate(note['meta']['tags']):
            print(f"{i+1}. {tag}")
        
        choice = self.get_user_input("请输入要移除的标签编号，或按Enter取消: ")
        
        try:
            index = int(choice) - 1
            if 0 <= index < len(note['meta']['tags']):
                tag_to_remove = note['meta']['tags'][index]
                if self.km.remove_tag(note_id, tag_to_remove):
                    print(f"标签 '{tag_to_remove}' 已移除。")
                else:
                    print("移除失败。")
                time.sleep(1)
        except ValueError:
            pass
    
    def run(self):
        """运行UI界面"""
        while True:
            self.clear_screen()
            self.display_menu()
            
            choice = self.get_user_input("请选择操作 (1-9): ")
            
            if choice == '1':
                self.create_note_menu()
            elif choice == '2':
                self.list_notes_menu()
            elif choice == '3':
                self.search_notes_menu()
            elif choice == '4':
                self.manage_tags_menu()
            elif choice == '5':
                self.import_document_menu()
            elif choice == '6':
                self.list_documents_menu()
            elif choice == '7':
                self.export_notes_menu()
            elif choice == '8':
                self.show_statistics_menu()
            elif choice == '9':
                print("感谢使用KnowBox！再见！")
                break
            else:
                print("无效的选择，请重试。")
                time.sleep(1)