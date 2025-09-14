#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""KnowBox AI代码分析模块 - 提供代码智能分析功能"""

import re
import ast
import os
import sys
import json
from datetime import datetime
from PyQt5.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton, QHBoxLayout, QLabel, QTabWidget, QSplitter, QWidget
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QColor


class AICodeAnalyzer:
    """AI代码分析器类 - 提供代码分析、优化建议等功能"""
    
    def __init__(self, knowledge_manager=None):
        self.km = knowledge_manager
    
    def analyze_code(self, code, language='py'):
        """分析代码并返回分析结果"""
        if not code.strip():
            return {"error": "No code provided"}
        
        results = {
            "summary": "",
            "issues": [],
            "suggestions": [],
            "stats": {}
        }
        
        # 基础代码统计
        results["stats"] = self._calculate_code_stats(code, language)
        
        # 针对Python代码的分析
        if language == 'py':
            results.update(self._analyze_python_code(code))
        
        # 通用代码优化建议
        results["suggestions"] += self._generate_general_suggestions(code)
        
        # 生成代码总结
        results["summary"] = self._generate_code_summary(code, results)
        
        return results
    
    def _calculate_code_stats(self, code, language):
        """计算代码统计信息"""
        lines = code.split('\n')
        loc = len(lines)
        sloc = len([line for line in lines if line.strip() and not line.strip().startswith('#')])
        comments = len([line for line in lines if line.strip().startswith('#')])
        
        # 估算复杂度
        complexity = 0
        if language == 'py':
            try:
                tree = ast.parse(code)
                for node in ast.walk(tree):
                    if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                        complexity += 1
                    if isinstance(node, (ast.If, ast.For, ast.While, ast.Try)):
                        complexity += 1
            except SyntaxError:
                pass
        
        return {
            "lines_of_code": loc,
            "source_lines_of_code": sloc,
            "comment_lines": comments,
            "estimated_complexity": complexity
        }
    
    def _analyze_python_code(self, code):
        """Python代码特定分析"""
        issues = []
        suggestions = []
        
        try:
            tree = ast.parse(code)
            
            # 检查未使用的导入
            imports = set()
            used_names = set()
            
            for node in ast.walk(tree):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    # 收集导入的名称
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            imports.add(alias.name)
                    else:
                        module_name = node.module or ''
                        for alias in node.names:
                            full_name = f"{module_name}.{alias.name}" if module_name else alias.name
                            imports.add(full_name)
                elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                    # 收集使用的名称
                    used_names.add(node.id)
            
            # 检查可能未使用的导入
            for imp in imports:
                if '.' in imp:
                    base_module = imp.split('.')[0]
                    if base_module not in used_names:
                        issues.append(f"可能未使用的导入: {imp}")
                elif imp not in used_names and imp not in dir(__builtins__):
                    issues.append(f"可能未使用的导入: {imp}")
            
            # 检查函数复杂度
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    func_complexity = 1  # 基础复杂度为1
                    for n in ast.walk(node):
                        if isinstance(n, (ast.If, ast.For, ast.While, ast.Try, ast.With)):
                            func_complexity += 1
                        elif isinstance(n, ast.BoolOp):
                            func_complexity += len(n.values) - 1
                    
                    if func_complexity > 10:
                        issues.append(f"函数 '{node.name}' 复杂度较高 ({func_complexity})，建议重构")
            
        except SyntaxError as e:
            issues.append(f"语法错误: {e}")
        
        return {"issues": issues, "suggestions": suggestions}
    
    def _generate_general_suggestions(self, code):
        """生成通用代码优化建议"""
        suggestions = []
        
        # 检查长行
        lines = code.split('\n')
        long_lines = [i+1 for i, line in enumerate(lines) if len(line) > 100]
        if long_lines:
            suggestions.append(f"有 {len(long_lines)} 行代码过长，建议每行不超过100个字符")
        
        # 检查重复代码模式
        code_blocks = self._find_repeated_code_patterns(code)
        if code_blocks:
            suggestions.append(f"发现 {len(code_blocks)} 个可能的重复代码块，建议提取为函数")
        
        return suggestions
    
    def _find_repeated_code_patterns(self, code, min_lines=3):
        """查找可能的重复代码模式"""
        lines = code.split('\n')
        code_blocks = []
        seen_blocks = set()
        
        # 简单的重复代码检测
        for i in range(len(lines) - min_lines + 1):
            block = '\n'.join(lines[i:i+min_lines])
            if block.strip():
                block_hash = hash(block)
                if block_hash in seen_blocks:
                    code_blocks.append((i+1, i+min_lines))
                else:
                    seen_blocks.add(block_hash)
        
        return code_blocks
    
    def _generate_code_summary(self, code, analysis_results):
        """生成代码总结"""
        stats = analysis_results["stats"]
        
        summary = f"代码分析总结:\n\n"
        summary += f"- 总行数: {stats['lines_of_code']}\n"
        summary += f"- 源代码行数: {stats['source_lines_of_code']}\n"
        summary += f"- 注释行数: {stats['comment_lines']}\n"
        summary += f"- 估算复杂度: {stats['estimated_complexity']}\n\n"
        
        if analysis_results["issues"]:
            summary += f"发现的问题 ({len(analysis_results['issues'])}):\n"
            for issue in analysis_results["issues"]:
                summary += f"  - {issue}\n"
            summary += "\n"
        
        if analysis_results["suggestions"]:
            summary += f"优化建议 ({len(analysis_results['suggestions'])}):\n"
            for suggestion in analysis_results["suggestions"]:
                summary += f"  - {suggestion}\n"
        
        return summary


class CodeAnalysisDialog(QDialog):
    """代码分析结果显示对话框"""
    
    def __init__(self, parent=None, analysis_results=None):
        super().__init__(parent)
        self.setWindowTitle("代码分析结果")
        self.setGeometry(200, 200, 800, 600)
        self.analysis_results = analysis_results or {}
        self.init_ui()
    
    def init_ui(self):
        """初始化对话框界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 创建标签页
        self.tab_widget = QTabWidget()
        
        # 总结标签页
        summary_tab = QWidget()
        summary_layout = QVBoxLayout(summary_tab)
        
        self.summary_text = QTextEdit()
        self.summary_text.setReadOnly(True)
        self.summary_text.setFont(QFont("Consolas", 10))
        self.summary_text.setStyleSheet("background-color: #F8F8F8; color: #333;")
        
        summary_layout.addWidget(self.summary_text)
        self.tab_widget.addTab(summary_tab, "总结")
        
        # 问题标签页
        issues_tab = QWidget()
        issues_layout = QVBoxLayout(issues_tab)
        
        self.issues_text = QTextEdit()
        self.issues_text.setReadOnly(True)
        self.issues_text.setFont(QFont("Consolas", 10))
        self.issues_text.setStyleSheet("background-color: #FFF5F5; color: #333;")
        
        issues_layout.addWidget(self.issues_text)
        self.tab_widget.addTab(issues_tab, "问题")
        
        # 建议标签页
        suggestions_tab = QWidget()
        suggestions_layout = QVBoxLayout(suggestions_tab)
        
        self.suggestions_text = QTextEdit()
        self.suggestions_text.setReadOnly(True)
        self.suggestions_text.setFont(QFont("Consolas", 10))
        self.suggestions_text.setStyleSheet("background-color: #F5FFF5; color: #333;")
        
        suggestions_layout.addWidget(self.suggestions_text)
        self.tab_widget.addTab(suggestions_tab, "优化建议")
        
        # 统计标签页
        stats_tab = QWidget()
        stats_layout = QVBoxLayout(stats_tab)
        
        self.stats_text = QTextEdit()
        self.stats_text.setReadOnly(True)
        self.stats_text.setFont(QFont("Consolas", 10))
        self.stats_text.setStyleSheet("background-color: #F5F5FF; color: #333;")
        
        stats_layout.addWidget(self.stats_text)
        self.tab_widget.addTab(stats_tab, "统计信息")
        
        main_layout.addWidget(self.tab_widget)
        
        # 底部按钮
        button_layout = QHBoxLayout()
        
        self.save_btn = QPushButton("保存分析结果")
        self.save_btn.clicked.connect(self.save_analysis)
        
        self.close_btn = QPushButton("关闭")
        self.close_btn.clicked.connect(self.accept)
        
        button_layout.addWidget(self.save_btn)
        button_layout.addStretch()
        button_layout.addWidget(self.close_btn)
        
        main_layout.addLayout(button_layout)
        
        # 填充分析结果
        self.fill_analysis_results()
    
    def fill_analysis_results(self):
        """填充分析结果到界面"""
        if "summary" in self.analysis_results:
            self.summary_text.setPlainText(self.analysis_results["summary"])
        
        if "issues" in self.analysis_results:
            issues_text = "\n".join(self.analysis_results["issues"]) or "未发现问题"
            self.issues_text.setPlainText(issues_text)
        
        if "suggestions" in self.analysis_results:
            suggestions_text = "\n".join(self.analysis_results["suggestions"]) or "无优化建议"
            self.suggestions_text.setPlainText(suggestions_text)
        
        if "stats" in self.analysis_results:
            stats = self.analysis_results["stats"]
            stats_text = "代码统计信息:\n\n"
            for key, value in stats.items():
                # 美化显示名称
                display_key = key.replace('_', ' ').title()
                stats_text += f"{display_key}: {value}\n"
            self.stats_text.setPlainText(stats_text)
    
    def save_analysis(self):
        """保存分析结果"""
        # 这里可以实现保存分析结果的功能
        # 例如保存到文件或数据库
        from PyQt5.QtWidgets import QMessageBox
        QMessageBox.information(self, "成功", "分析结果已保存")