#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""KnowBox核心模块 - 实现知识管理功能"""

import os
import json
import shutil
import re
import hashlib
from datetime import datetime
from pathlib import Path

# 尝试导入文档处理库
try:
    import PyPDF2
    HAS_PYPDF2 = True
except ImportError:
    HAS_PYPDF2 = False

try:
    import docx
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False


class KnowledgeManager:
    """知识管理器类，负责管理笔记、文档和搜索功能"""
    
    def __init__(self, data_dir):
        """初始化知识管理器"""
        self.data_dir = data_dir
        self.notes_dir = os.path.join(data_dir, 'notes')
        self.documents_dir = os.path.join(data_dir, 'documents')
        self.meta_file = os.path.join(data_dir, 'metadata.json')
        
        # 初始化目录结构
        self._init_directories()
        
        # 加载元数据
        self.metadata = self._load_metadata()
        
    def _init_directories(self):
        """初始化数据目录结构"""
        for dir_path in [self.data_dir, self.notes_dir, self.documents_dir]:
            if not os.path.exists(dir_path):
                os.makedirs(dir_path)
    
    def _load_metadata(self):
        """加载元数据文件"""
        if os.path.exists(self.meta_file):
            try:
                with open(self.meta_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}
    
    def _save_metadata(self):
        """保存元数据文件"""
        try:
            with open(self.meta_file, 'w', encoding='utf-8') as f:
                json.dump(self.metadata, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存元数据失败: {str(e)}")
    
    def create_note(self, title, content, tags=None):
        """创建新笔记"""
        # 生成唯一ID
        note_id = datetime.now().strftime('%Y%m%d_%H%M%S')
        note_filename = f"{note_id}.txt"
        note_path = os.path.join(self.notes_dir, note_filename)
        
        # 保存笔记内容
        try:
            with open(note_path, 'w', encoding='utf-8') as f:
                f.write(content)
        except Exception as e:
            print(f"保存笔记失败: {str(e)}")
            return None
        
        # 更新元数据
        note_meta = {
            'id': note_id,
            'title': title,
            'path': note_path,
            'type': 'note',
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat(),
            'tags': tags or []
        }
        
        self.metadata[note_id] = note_meta
        self._save_metadata()
        
        return note_id
    
    def get_note(self, note_id):
        """获取笔记内容"""
        if note_id not in self.metadata:
            return None
        
        meta = self.metadata[note_id]
        if meta['type'] != 'note':
            return None
        
        try:
            with open(meta['path'], 'r', encoding='utf-8') as f:
                content = f.read()
            return {'meta': meta, 'content': content}
        except Exception as e:
            print(f"读取笔记失败: {str(e)}")
            return None
    
    def update_note(self, note_id, title=None, content=None, tags=None):
        """更新笔记"""
        if note_id not in self.metadata:
            return False
        
        meta = self.metadata[note_id]
        if meta['type'] != 'note':
            return False
        
        # 更新内容
        if content is not None:
            try:
                with open(meta['path'], 'w', encoding='utf-8') as f:
                    f.write(content)
            except Exception as e:
                print(f"更新笔记内容失败: {str(e)}")
                return False
        
        # 更新元数据
        if title is not None:
            meta['title'] = title
        if tags is not None:
            meta['tags'] = tags
        meta['updated_at'] = datetime.now().isoformat()
        
        self._save_metadata()
        return True
    
    def delete_note(self, note_id):
        """删除笔记"""
        if note_id not in self.metadata:
            return False
        
        meta = self.metadata[note_id]
        if meta['type'] != 'note':
            return False
        
        # 删除文件
        try:
            if os.path.exists(meta['path']):
                os.remove(meta['path'])
        except Exception as e:
            print(f"删除笔记文件失败: {str(e)}")
            return False
        
        # 删除元数据
        del self.metadata[note_id]
        self._save_metadata()
        return True
    
    def list_notes(self, tag=None):
        """列出所有笔记，可按标签过滤"""
        notes = []
        for note_id, meta in self.metadata.items():
            if meta['type'] == 'note':
                if tag is None or tag in meta['tags']:
                    notes.append(meta)
        
        # 按创建时间排序
        notes.sort(key=lambda x: x['created_at'], reverse=True)
        return notes
    
    def search_notes(self, keyword):
        """搜索笔记内容"""
        results = []
        keyword_lower = keyword.lower()
        
        for note_id, meta in self.metadata.items():
            if meta['type'] == 'note':
                try:
                    with open(meta['path'], 'r', encoding='utf-8') as f:
                        content = f.read().lower()
                    
                    # 检查标题和内容
                    if keyword_lower in meta['title'].lower() or keyword_lower in content:
                        results.append(meta)
                except Exception:
                    continue
        
        return results
    
    def add_tag(self, item_id, tag):
        """为项目添加标签"""
        if item_id not in self.metadata:
            return False
        
        if tag not in self.metadata[item_id]['tags']:
            self.metadata[item_id]['tags'].append(tag)
            self.metadata[item_id]['updated_at'] = datetime.now().isoformat()
            self._save_metadata()
        return True
    
    def remove_tag(self, item_id, tag):
        """移除项目的标签"""
        if item_id not in self.metadata:
            return False
        
        if tag in self.metadata[item_id]['tags']:
            self.metadata[item_id]['tags'].remove(tag)
            self.metadata[item_id]['updated_at'] = datetime.now().isoformat()
            self._save_metadata()
        return True
    
    def get_all_tags(self):
        """获取所有标签"""
        tags = set()
        for meta in self.metadata.values():
            if 'tags' in meta:
                tags.update(meta['tags'])
        return sorted(tags)
    
    def import_document(self, file_path, title=None, tags=None):
        """导入文档文件"""
        if not os.path.exists(file_path):
            print(f"文件不存在: {file_path}")
            return None
        
        # 生成唯一ID
        doc_id = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # 获取文件名和扩展名
        filename = os.path.basename(file_path)
        _, ext = os.path.splitext(filename)
        ext = ext.lower()
        
        # 复制文件到documents目录
        doc_filename = f"{doc_id}{ext}"
        doc_path = os.path.join(self.documents_dir, doc_filename)
        
        try:
            shutil.copy2(file_path, doc_path)
        except Exception as e:
            print(f"复制文件失败: {str(e)}")
            return None
        
        # 尝试提取文本内容（如果支持的格式）
        content_preview = ""
        if ext == '.txt':
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content_preview = f.read(500)  # 读取前500个字符作为预览
            except Exception:
                pass
        elif ext == '.pdf' and HAS_PYPDF2:
            try:
                content_preview = self._extract_text_from_pdf(file_path)
            except Exception:
                pass
        elif ext in ['.docx'] and HAS_DOCX:
            try:
                content_preview = self._extract_text_from_docx(file_path)
            except Exception:
                pass
        
        # 设置标题
        if not title:
            title = os.path.splitext(filename)[0]
        
        # 更新元数据
        doc_meta = {
            'id': doc_id,
            'title': title,
            'path': doc_path,
            'original_path': file_path,
            'type': 'document',
            'format': ext[1:],  # 去掉点号
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat(),
            'tags': tags or [],
            'content_preview': content_preview[:500]  # 限制预览长度
        }
        
        self.metadata[doc_id] = doc_meta
        self._save_metadata()
        
        return doc_id
    
    def _extract_text_from_pdf(self, file_path):
        """从PDF文件中提取文本"""
        text = ""
        try:
            with open(file_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                for page in reader.pages:
                    text += page.extract_text() or ""
                    if len(text) > 500:
                        break
        except Exception as e:
            print(f"提取PDF文本失败: {str(e)}")
        return text[:500]
    
    def _extract_text_from_docx(self, file_path):
        """从DOCX文件中提取文本"""
        text = ""
        try:
            doc = docx.Document(file_path)
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
                if len(text) > 500:
                    break
        except Exception as e:
            print(f"提取DOCX文本失败: {str(e)}")
        return text[:500]
    
    def list_documents(self, tag=None):
        """列出所有文档"""
        docs = []
        for doc_id, meta in self.metadata.items():
            if meta['type'] == 'document':
                if tag is None or tag in meta['tags']:
                    docs.append(meta)
        
        # 按创建时间排序
        docs.sort(key=lambda x: x['created_at'], reverse=True)
        return docs
    
    def export_notes(self, export_dir):
        """导出所有笔记"""
        if not os.path.exists(export_dir):
            os.makedirs(export_dir)
        
        exported_count = 0
        
        for note_id, meta in self.metadata.items():
            if meta['type'] == 'note':
                try:
                    # 读取笔记内容
                    with open(meta['path'], 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    # 创建导出文件路径
                    safe_title = re.sub(r'[\\/:*?"<>|]', '_', meta['title'])
                    export_path = os.path.join(export_dir, f"{safe_title}_{note_id}.txt")
                    
                    # 写入导出文件
                    with open(export_path, 'w', encoding='utf-8') as f:
                        f.write(f"# {meta['title']}\n\n")
                        if meta['tags']:
                            f.write(f"Tags: {', '.join(meta['tags'])}\n\n")
                        f.write(f"Created: {meta['created_at']}\n")
                        if meta['created_at'] != meta['updated_at']:
                            f.write(f"Updated: {meta['updated_at']}\n\n")
                        f.write("="*50 + "\n\n")
                        f.write(content)
                    
                    exported_count += 1
                except Exception as e:
                    print(f"导出笔记失败 (ID: {note_id}): {str(e)}")
        
        return exported_count
    
    def get_statistics(self):
        """获取系统统计信息"""
        stats = {
            'total_notes': 0,
            'total_documents': 0,
            'total_tags': 0,
            'notes_by_tag': {},
            'recent_notes': []
        }
        
        # 统计笔记和文档数量
        for meta in self.metadata.values():
            if meta['type'] == 'note':
                stats['total_notes'] += 1
                # 统计标签
                for tag in meta.get('tags', []):
                    if tag not in stats['notes_by_tag']:
                        stats['notes_by_tag'][tag] = 0
                    stats['notes_by_tag'][tag] += 1
            elif meta['type'] == 'document':
                stats['total_documents'] += 1
        
        # 获取所有标签数量
        stats['total_tags'] = len(self.get_all_tags())
        
        # 获取最近的5条笔记
        all_notes = [meta for meta in self.metadata.values() if meta['type'] == 'note']
        all_notes.sort(key=lambda x: x['created_at'], reverse=True)
        stats['recent_notes'] = all_notes[:5]
        
        return stats