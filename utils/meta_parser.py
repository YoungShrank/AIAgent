import inspect
from typing import get_type_hints, Any
import re
class ToolMetaParser:
    """工具元数据解析器（可复用组件）"""
    
    def __init__(self, target_class):
        self.target_class = target_class
        self.methods_meta = {}
        pass

    def parse_class(self):
        """解析类的方法"""
        for name, method in inspect.getmembers(self.target_class, inspect.ismethod):
            if name.startswith('_'):
                continue
            self.methods_meta[name] = ToolMetaParser.parse_method(method)

    @staticmethod
    def parse_method(method) -> dict:
        """解析方法的参数和返回类型"""
        return {}
        
    @staticmethod
    def get_method_doc(method) -> str:
        """获取方法的文档字符串"""
        return inspect.getdoc(method) or ""
    
if __name__ == "__main__":
    parser = ToolMetaParser(ToolMetaParser)
    def test_wrapper(func):
        def wrapper(*args, **kwargs):
            return func(*args, **kwargs)
        wrapper.__doc__ = func.__doc__
        return wrapper
    @test_wrapper
    def test_method(a: int, b: str) -> bool:
        """测试方法
        Args:
            a: 整数参数
            b: 字符串参数
        Returns:
            布尔值
        """
        return True
    print(ToolMetaParser.get_method_doc(test_method))