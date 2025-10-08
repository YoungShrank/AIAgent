import json
from typing import Callable
import argparse
import inspect
class BreakPoint:
    """
    支持断点：执行中断，人工介入。
    """
    API = {}
    CONTEXT = {}
    ENABLE = False

    @staticmethod
    def register_builtin_api():
        """
        注册内置API
        """
        BreakPoint.register_if_not_exist("store_and_load", BreakPoint.store_and_load)
        BreakPoint.register_if_not_exist("load_and_store", BreakPoint.load_and_store)
        BreakPoint.register_if_not_exist("load", BreakPoint.load)
    
    @staticmethod
    def enable():
        """
        启用断点
        """
        BreakPoint.ENABLE = True
    @staticmethod
    def disable():
        """
        禁用断点
        """
        BreakPoint.ENABLE = False

    @staticmethod
    def break_point(tip = "", default_value = ""):
        """
        断点操作
        """
        if not BreakPoint.ENABLE:
            return default_value
        print("开始断点： ", tip)
        BreakPoint.register_builtin_api()
        result = ""
        while True:
            command = input("请输入命令：")
            if command == "exit":
                break
            elif command == "list":
                for api in BreakPoint.API:
                    print(api)
            else:
                try:
                    func, args = BreakPoint.parse_cmd(command)
                    if func is None:
                        print("命令不存在")
                        continue
                    result = func(**args)
                except Exception as e:
                    print("命令执行失败 :", e)
                    result = str(e)
        return result
    
    @staticmethod
    def parse_cmd(cmd: str):
        """
        解析命令
        """
        api = cmd.strip().split(" ")[0]
        args = cmd.strip().split(" ")[1:]
        func, arg_parser = BreakPoint.API.get(api, (None, argparse.ArgumentParser()))
        ## args 转dict
        args = arg_parser.parse_args(args)
        args = vars(args)
        return func, args
        
        
    @staticmethod
    def register_api(api_name:str, api_func:Callable):
        """
        中断的时候可执行的操作
        """
        # 通过解析api_func的函数头，生成argparse的参数
        arg_parser = argparse.ArgumentParser()
        parameters = inspect.signature(api_func).parameters
        for param in parameters:
            arg_parser.add_argument(param)

        BreakPoint.API[api_name] = api_func, arg_parser
    @staticmethod
    def register_if_not_exist(api_name:str, api_func:Callable):
        """
        如果不存在则注册
        """
        if api_name not in BreakPoint.API:
            BreakPoint.register_api(api_name, api_func)
    @staticmethod
    def store_and_load(key):
        with open("tenp.txt", "w", encoding="utf8") as f:
            f.write(BreakPoint.CONTEXT[key])
        wait = input("请输入任意字符继续：")
        with open("tenp.txt", "r", encoding="utf8") as f:
            return f.read()
    @staticmethod
    def load_and_store():
        with open("tenp.txt", "r", encoding="utf8") as f:
            content = f.read()
            js = {"content" : content}
        with open("tenp.txt", "w", encoding="utf8") as f:
            js = json.dumps(js, ensure_ascii=False, indent=4)
            f.write(js)
        return js
    
    @staticmethod
    def load():
        """
        加载
        """
        with open("tenp.txt", "r", encoding="utf8") as f:
            return f.read()
            
    @staticmethod
    def put_context(key, value):
        """
        存储上下文
        """
        BreakPoint.CONTEXT[key] = value
    @staticmethod
    def get_context(key):
        """
        获取上下文
        """
        return BreakPoint.CONTEXT.get(key, None)


class BreakPointTest:
    """
    测试断点
    """
    @staticmethod
    def test():
        """
        测试
        """
        BreakPoint.put_context("primary", "测试上下文")
        BreakPoint.register_api("api", BreakPointTest.api)
        BreakPointTest.method()
    @staticmethod
    def method():
        """
        测试方法
        """
        print("测试方法")
        # 测试断点
        BreakPoint.break_point()
        print("测试方法结束")
    @staticmethod
    def api(param):
        """
        测试API
        """
        print("测试API: " + param)

if __name__ == "__main__":
    BreakPointTest.test()