# 与文件系统交互的接口
import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import os
import pathlib
from pathlib import Path
import re
from typing import List, Dict, Union
from datetime import datetime
import json
import re
from ragapi import get_rag_api,BaseRagApi
import logging
logging.basicConfig(level=logging.INFO)

# 异常处理修饰器
def handle_errors(func):
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            return json.dumps({"status": "error", "error": str(e)})
    wrapper.__doc__ = func.__doc__
    return wrapper

class ToolSystem:
    rag:BaseRagApi
    @staticmethod
    def init_rag(**kwargs):
        """初始化rag"""
        ToolSystem.rag =get_rag_api(**kwargs) # 待重构

    @staticmethod
    @handle_errors
    def list_directory(params: dict) -> str:
        """列出目录内容
        Args:
            params: {
                "path": "目标路径（必需）",
                "pattern": "文件名/目录包含的匹配模式（可选，默认.*）， 模式为正则表达式,如.*\\.py$或py"。易错点：1.转义符号数量2.正则不够robust。
            }
        Returns:
            JSON字符串格式: {
                "status": "success/error",
                "data": [文件元数据列表],
                "error": "错误信息（可选）"
            }
        """
        path = params.get('path', '')
        pattern = params.get('pattern', '.*')
        entries = []
        for entry in os.listdir(path):
            if not re.search(pattern, entry):
                continue
            full_path = os.path.join(path, entry)
            entries.append({
                "name": entry,
                "type": "directory" if os.path.isdir(full_path) else "file"
            })
        return json.dumps({"status": "success", "data": entries})

    @staticmethod
    @handle_errors
    def read_file(params: dict) -> str:
        """读取文件内容，一般需避免读取整个文件,避免大段读取（50行内为宜），而是按需精准读取（1.通过其他工具定位2.分段读取）。

        Args:
            params: {
                "path": "文件路径（必需）",
                "start": 起始行（从0开始）,
                "end": 结束行（exclusive）
            }
        Returns:
            JSON字符串格式: {
                "status": "success/error",
                "content": "文件内容",
                "error": "错误信息（可选）"
            }
        """
        # 实现
        path = params.get('path', '')
        start = params.get('start', 0)
        end = params.get('end', None)
        with open(path, 'r', encoding="utf8") as f:
            lines = f.readlines()
            content = ''.join(lines[start:end])
        return json.dumps({"status": "success", "content": content})

    @staticmethod
    @handle_errors
    def search_files(params: dict) -> str:
        """文件搜索
        Args:
            params: {
                "root_dir": "搜索根目录（必需）",
                "pattern": "文件名包含的匹配模式（可选，默认.*）， 模式为正则表达式,如.*\\.py$"。易错点：1.转义符号数量2.和find_content混淆3.正则不够robust。
            }
        Returns:
            JSON字符串格式: {
                "status": "success/error",
                "matches": [匹配路径列表],
                "error": "错误信息（可选）"
            }
        """
        root_dir = params.get('root_dir', '')
        pattern = params.get('pattern', '.*')
        matches = []
        for root, dirs, files in os.walk(root_dir):
            for file in files:
                if re.search(pattern, file):
                    matches.append(os.path.join(root, file))
        return json.dumps({"status": "success", "matches": matches})

    @staticmethod
    @handle_errors
    def get_file_info(params: dict) -> str:
        """获取文件信息
        Args:
            params: {
                "path": "文件路径（必需）"
            }
        Returns:
            JSON字符串格式: {
                "status": "success/error",
                "info": {文件信息字典},
                "error": "错误信息（可选）"
            }
        """
        path = params.get('path', '')
        info = os.stat(path)
        return json.dumps({"status": "success", "info": info})

    @staticmethod
    @handle_errors
    def query_rag(params: dict):
        """
        （推荐5次调用工具至少用1次）
        通过语义匹配，查询向量数据库，获取相关知识，包含了前人的经验和智慧，推荐在任务中适时使用，可以快速建立系统上下文，还有助于知识的演进。使用时注意仅供参考，请结合事实辩证采纳
        Args:
            params: {
                "query_text" : "用于检索而输入的小段文本"
            }
        Returns:
            JSON字符串格式: {
                "status": "success/error",
                "text": "匹配的文本知识",
                "error": "错误信息（可选）"
            }
        """
        query_text = params.get('query_text', '')
        text = ToolSystem.rag.query_text(query_text)
        return json.dumps({"status": "success", "text": text})   

    @staticmethod
    @handle_errors
    def find_content(params: dict) -> str:
        """在文件/文件夹下查找内容，可以选择只返回行号，或者行号和内容。易错点：1.转义符号数量2.正则不够robust。
        Args:
            params: {
                "path": "搜索路径（必需）",
                "content_pattern": "要查找的内容的模式（必需），模式为正则表达式,如def\\s+.*\\(",
                "with_content": 是否返回内容（可选，默认False） ,
                "pattern": "文件名包含的匹配模式（可选，默认.*）， 模式为正则表达式，如.*\\.py$"
            }
        Returns:
            JSON字符串格式: {
                "status": "success/error",
                "results": [搜索结果列表],
                "error": "错误信息（可选）"
            }
        """
        path = params.get('path', '')
        content_pattern = params.get('content_pattern', '')
        with_content = params.get('with_content', False)
        results = []#文件情况？
        full_paths = Path(path).rglob('*') if Path(path).is_dir() else [Path(path)]
        for full_path in full_paths:
            if not re.search(params.get('pattern', '.*'), full_path.name):
                continue
            file_results = []
            try:
                with open(full_path, 'r', encoding="utf8") as f:
                    for i, line in enumerate(f):
                        if re.search(content_pattern, line):
                            if with_content:
                                file_results.append({"line": i, "content": line})
                            else:
                                file_results.append({"line": i})
            except Exception as e:
                tip = f"Error reading file {full_path}: {e}"
                # file_results.append({"line": -1, "error": tip})
            if file_results:
                results.append({"file": str(full_path), "results": file_results})
        return json.dumps({"status": "success", "results": results})
if __name__ == "__main__":
    print(ToolSystem.find_content({"path": r"D:\WorkPlace\github\backend_logic_y2_1", "content_pattern": "def\\s+.*\\(", "with_content": True, "pattern": ".*\\.py$"}))
    #print(ToolSystem.read_file({"path": r"D:\WorkPlace\trae\ai-agent\main.py", "start": 0, "end": 10}))
    # rag
    print(ToolSystem.query_rag({"query_text": "如何使用python"}))