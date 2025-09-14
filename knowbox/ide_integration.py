# -*- coding: utf-8 -*-

"""KnowBox IDE集成模块 - 实现与IDE的集成功能"""

import os
import json
from datetime import datetime
from pathlib import Path
from knowbox.core import KnowledgeManager


class IDEIntegration:
    """IDE集成类，提供与各种IDE集成的接口"""
    
    def __init__(self, data_dir=None):
        """初始化IDE集成模块"""
        # 如果未指定数据目录，使用默认位置
        if data_dir is None:
            # 尝试从环境变量获取IDE工作目录
            self.ide_workspace = os.environ.get('IDE_WORKSPACE', os.getcwd())
            # 在工作目录下创建.notes文件夹存储笔记
            self.notes_dir = os.path.join(self.ide_workspace, '.notes')
            os.makedirs(self.notes_dir, exist_ok=True)
            data_dir = self.notes_dir
            
        # 初始化知识管理器
        self.km = KnowledgeManager(data_dir)
        
        # 记录当前IDE信息
        self.current_ide = self._detect_ide()
        
    def _detect_ide(self):
        """检测当前运行的IDE"""
        # 实际应用中可以根据环境变量或进程信息检测IDE
        # 这里仅作示例
        ide_env_vars = {
            'VSCODE_PID': 'vscode',
            'PYCHARM_HOSTED': 'pycharm',
            'JEDITERM_API_KEY': 'intellij',
            'GITHUB_CODESPACES': 'github_codespaces',
            'CODESANDBOX': 'codesandbox'
        }
        
        for var, ide in ide_env_vars.items():
            if var in os.environ:
                return ide
        
        return 'unknown'
    
    def create_project_note(self, title, content, tags=None, related_file=None):
        """创建与项目文件相关联的笔记"""
        # 添加项目相关标签
        project_tags = tags or []
        project_name = os.path.basename(self.ide_workspace)
        if project_name not in project_tags:
            project_tags.append(project_name)
            
        # 如果提供了相关文件，将文件路径添加到标签
        if related_file:
            # 转换为相对于工作区的路径
            rel_path = os.path.relpath(related_file, self.ide_workspace)
            # 将路径中的分隔符替换为下划线，作为标签
            path_tag = f"file:{rel_path.replace(os.sep, '_')}"
            project_tags.append(path_tag)
            
        # 创建笔记
        note_id = self.km.create_note(title, content, project_tags)
        
        # 如果有相关文件，创建关联元数据
        if related_file and note_id:
            # 在笔记内容前添加文件关联信息
            note = self.km.get_note(note_id)
            if note:
                linked_content = f"[关联文件: {related_file}]\n\n" + note['content']
                self.km.update_note(note_id, title, linked_content, project_tags)
        
        return note_id
    
    def get_notes_for_file(self, file_path):
        """获取与特定文件关联的所有笔记"""
        # 获取相对于工作区的路径
        rel_path = os.path.relpath(file_path, self.ide_workspace)
        # 构建路径标签
        path_tag = f"file:{rel_path.replace(os.sep, '_')}"
        
        # 查找具有该标签的所有笔记
        notes = self.km.list_notes(path_tag)
        return notes
    
    def get_project_notes(self, tag=None):
        """获取当前项目的所有笔记"""
        project_name = os.path.basename(self.ide_workspace)
        if tag:
            # 同时按项目名和标签筛选
            project_notes = self.km.list_notes(project_name)
            return [note for note in project_notes if tag in note['tags']]
        else:
            # 仅按项目名筛选
            return self.km.list_notes(project_name)
    
    def create_code_snippet(self, title, code, language, tags=None, related_file=None):
        """创建代码片段笔记"""
        # 添加代码相关标签
        code_tags = tags or []
        code_tags.append(f"code:{language}")
        
        # 格式化代码内容
        formatted_code = f"```\{language}\n{code}\n```"
        
        # 创建笔记
        return self.create_project_note(title, formatted_code, code_tags, related_file)
    
    def search_in_project_notes(self, query):
        """在当前项目的笔记中搜索"""
        project_name = os.path.basename(self.ide_workspace)
        project_notes = self.km.list_notes(project_name)
        
        # 在笔记内容和标题中搜索
        results = []
        for note in project_notes:
            note_detail = self.km.get_note(note['id'])
            if note_detail:
                if (query.lower() in note_detail['meta']['title'].lower() or 
                    query.lower() in note_detail['content'].lower()):
                    results.append(note_detail)
        
        return results
    
    def export_project_notes(self, export_path=None):
        """导出当前项目的所有笔记"""
        if export_path is None:
            # 默认导出到工作区根目录
            project_name = os.path.basename(self.ide_workspace)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            export_path = os.path.join(self.ide_workspace, 
                                      f"{project_name}_notes_export_{timestamp}.json")
        
        # 获取所有项目笔记
        project_notes = self.get_project_notes()
        
        # 构建导出数据
        export_data = {
            'export_time': datetime.now().isoformat(),
            'project_name': os.path.basename(self.ide_workspace),
            'project_path': self.ide_workspace,
            'notes_count': len(project_notes),
            'notes': []
        }
        
        # 为每条笔记添加详细内容
        for note in project_notes:
            note_detail = self.km.get_note(note['id'])
            if note_detail:
                export_data['notes'].append({
                    'id': note_detail['meta']['id'],
                    'title': note_detail['meta']['title'],
                    'content': note_detail['content'],
                    'created_at': note_detail['meta']['created_at'],
                    'updated_at': note_detail['meta']['updated_at'],
                    'tags': note_detail['meta']['tags']
                })
        
        # 保存导出文件
        with open(export_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, ensure_ascii=False, indent=2)
        
        return export_path


class VSCodeIntegration(IDEIntegration):
    """VSCode特定集成"""
    
    def __init__(self):
        # VSCode中使用扩展存储路径
        vscode_extension_path = os.environ.get('VSCODE_EXTENSION_PATH', None)
        if vscode_extension_path:
            data_dir = os.path.join(vscode_extension_path, 'knowbox_data')
        else:
            data_dir = None
        
        super().__init__(data_dir)
        
    def create_vscode_snippet(self, title, code, language, snippet_prefix, snippet_body=None):
        """创建VSCode代码片段"""
        # 如果未提供snippet_body，使用code作为body
        if snippet_body is None:
            # 将代码按行分割，并转义特殊字符
            snippet_body_lines = code.split('\n')
        else:
            snippet_body_lines = snippet_body
        
        # 创建VSCode片段格式的笔记
        snippet_content = f"""
# VSCode Snippet
## Prefix: {snippet_prefix}
## Language: {language}

```json
"{title}": {{
    "prefix": "{snippet_prefix}",
    "body": [
        {','.join([f'"{line}"' for line in snippet_body_lines])}
    ],
    "description": "{title}"
}}
```
"""
        
        # 创建笔记
        return self.create_code_snippet(title, snippet_content, 'json', ['vscode_snippet'])


# 工厂函数，根据环境返回适当的IDE集成实例
def get_ide_integration():
    """获取适合当前环境的IDE集成实例"""
    # 检测当前IDE
    ide_env_vars = {
        'VSCODE_PID': VSCodeIntegration,
        # 可以添加其他IDE的检测和对应的集成类
    }
    
    for var, integration_class in ide_env_vars.items():
        if var in os.environ:
            return integration_class()
    
    # 默认返回基础IDE集成
    return IDEIntegration()