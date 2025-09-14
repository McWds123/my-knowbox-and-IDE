#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""KnowBox - 个人知识管理系统 & 集成开发环境"""

from .core import KnowledgeManager
from .ui import SimpleUI
from .ide_integration import IDEIntegration, VSCodeIntegration, get_ide_integration
from .ide import KnowBoxIDE, run_ide

__version__ = "0.1.0"
__all__ = ["KnowledgeManager", "SimpleUI", "IDEIntegration", "VSCodeIntegration", "get_ide_integration", "KnowBoxIDE", "run_ide"]