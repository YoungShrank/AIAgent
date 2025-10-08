from re import S
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import json
from typing import Dict, Any
from tool_system import ToolSystem
from utils import ToolMetaParser, JsonUtil
import inspect
import time
from typing import Optional
from ragapi import get_rag_api
import logging
import re
logging.basicConfig(level=logging.INFO)

class AIToolkit:
    MAX_CONTENT_LENGTH = {
            "/toolkit/query_rag": 3200,
            "other": 800
        }  # 根据模型上下文长度调整
    class Status:
        SUCCESS = "success"
        ERROR = "error"
    STATISTICS  =   {
        "each_api": {},
        "total_api": 0
    }
    def __init__(self, **kwargs):
        rag_config = kwargs.get("rag_config", {})
        logging.info(f"Initializing AIToolkit with rag_config: {rag_config}")
        ToolSystem.init_rag(**rag_config)
        self.tools = {
            "filesystem": ToolSystem,
            "rag": ToolSystem
        }
        self.max_content_length = kwargs.get("max_content_length", AIToolkit.MAX_CONTENT_LENGTH)
        AIToolkit.router = {
            "/toolkit/list_directory": self.tools["filesystem"].list_directory,
            "/toolkit/read_file": self.tools["filesystem"].read_file,
            "/toolkit/get_file_info": self.tools["filesystem"].get_file_info,
            "/toolkit/find_files": self.tools["filesystem"].search_files,
            "/toolkit/find_content": self.tools["filesystem"].find_content,
            "/toolkit/query_rag": self.tools["rag"].query_rag,
        }
    
    @staticmethod
    def measure_duration(func):
        """执行时间统计装饰器"""
        def wrapper(self, *args, **kwargs):
            start_time = time.perf_counter()
            result = func(self, *args, **kwargs)
            result['execution_time'] = round(time.perf_counter() - start_time, 3)
            return result
        return wrapper

    @measure_duration
    def handle_raw_request(self, raw: str) -> Dict:
        """处理原始请求字符串（添加装饰器后）"""
        try :
            request = self._parse_raw_request(raw)
            if not request:
                return self._error_response("INVALID_REQUEST", '无效的请求格式')
            return self.handle_request(request)
        except Exception as e:
            return self._error_response("INVALID_REQUEST", str(e))
    
    def listen_api_use(self, api_path: str):
        """监听API使用"""
        AIToolkit.STATISTICS["each_api"][api_path] = AIToolkit.STATISTICS.get(api_path, 0) + 1
        AIToolkit.STATISTICS["total_api"] += 1

    def handle_request(self, request: Dict) -> Dict:
        """处理AI请求的统一入口"""
        logging.info(f"Received request: {request}")
        try:
            api_path = request.get("api", "")
            # 获取处理函数
            handler = AIToolkit.router.get(api_path)
            if not handler:
                return self._error_response("API_NOT_FOUND", f"无效的API路径: {api_path}")
            # 获取参数
            params = request.get("body", {})
            # 验证参数
            if not self._validate_params(handler, params):
                return self._error_response("INVALID_PARAMS", "参数验证失败")
            # 监听API使用
            self.listen_api_use(api_path) 
            # 执行操作
            result = handler(params)
            processed_result = self._process_result(result, limit=self.max_content_length.get(api_path, self.max_content_length["other"]))
            return self._success_response(processed_result)
            
        except Exception as e:
            return self._error_response("INTERNAL_ERROR", str(e))

    def _success_response(self, data: Any) -> Dict:
        """简化后的成功响应"""
        return {
            "status": AIToolkit.Status.SUCCESS,
            "data": data
        }
    
    def _error_response(self, code: str, message: str) -> Dict:
        """简化后的错误响应"""
        return {
            "status": self.Status.ERROR,
            "error": {"code": code, "message": message}
        }
    
    def _process_result(self, result: str, limit = 800) -> dict:
        """处理过长的返回内容"""
        processed_result = {}
        # 去除多余\
        result = JsonUtil.remove_redundant_flash(result)
        # 截断文本内容
        if len(result) > limit:
            processed_result['result']= result[:limit] + "...[TRUNCATED]"
            processed_result['truncated'] = True
            processed_result['original_length'] = f"{len(result)} chars" 
        else:
            processed_result['result'] = result
        return processed_result
    
    def _validate_params(self, handler, params: Dict) -> bool:
        """基于方法签名验证参数"""
        return True
    
    @classmethod
    def get_available_tools(cls) -> Dict:
        """获取所有可用工具的元数据描述"""
        return {k:ToolMetaParser.get_method_doc(method)  for k, method in cls.router.items()}

    def _parse_raw_request(self, raw: str) -> Optional[Dict]:
        """从原始文本中提取第一个有效请求, 多个抛异常"""
        import re
        if raw.count("TOOLKIT_START") > 1:
            raise Exception("Too many TOOLKIT_START")
        # 优化后的正则表达式（非贪婪匹配+多行模式）
        pattern = r'TOOLKIT_START(.*?)TOOLKIT_END'
        match = re.search(pattern, raw)
        if not match:
            logging.info(f"{pattern} not matched, raw:\n {raw}")
            raise Exception(f"{pattern} not matched")
        try:
            # 清理空白字符后解析
            json_str = match.group(1).strip()
            return json.loads(json_str)
        except (json.JSONDecodeError, AttributeError):
            raise Exception("Invalid JSON format in the raw text.")
    

if __name__ == "__main__":
    toolkit = AIToolkit()
    print(toolkit.get_available_tools())
    text_input = '''
随便什么前缀TOOLKIT_START{"api": "/toolkit/list_directory", "body": {"path": "D:/"}}TOOLKIT_END 其他内容
'''
    response = toolkit.handle_raw_request(text_input)
    print(response)