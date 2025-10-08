import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import json
from aiapi import DeepSeekAPI
from utils import ThreadInterruptUtil
from interact import AIToolkit
import time
if __name__ == "__main__":
    t = time.strftime("%d-%H-%M", time.localtime());
    
    toolkit = AIToolkit()
    available_tools = toolkit.get_available_tools()
    help = """
    1. 工具的调用格式为:
    TOOLKIT_START{"api": "路由", "body": 参数}TOOLKIT_END
    如 TOOLKIT_START{"api": "/toolkit/list_directory", "body": {"path": "D:/"}}TOOLKIT_END
    注意，1.只要你的回答包含TOOLKIT_START和TOOLKIT_END，就会被认为是工具调用 2.每次只能调用一个工具3. 过长的返回结果会截断。
    """
    task = r"""
    注意：本任务为持续探索任务，无终止条件
    我有一个项目，项目路径D:\WorkPlace\github\backend_logic_y2_1， 分析introduce的逻辑和在项目中的地位，要求：1.持续分析，通过系统分析和关联分析不断深化了解2.客观严谨，任何结论都需要证据链
    """
    content = {
        "msg_from_assistant": "助手还没有发来消息",
        "rule": "你好,现在你是一个思维缜密，善用工具的智能助手,你需要和另一名助手合作完成task中的任务(给另一名助手的消息 应该至少含1.对对方的消息反馈（批判接受,一定要批判接受，必要时依据事实严密论证指出其错误） 2.结论分享(含证据链，最好有交叉验证)，注意给助手的消息要简洁且尊重事实，事实)，你可以使用available_tools中的工具，请严格确保**输出格式和output**一致，一致！",
        "task": task,
        "available_tools": available_tools,
        "help": help,
        "output": "### 观察到的现象  ### 分析 ### 证据链以及结论 ### 后续计划 ### 本次调用 ### 给另一名助手的消息"  
        }

    ## 信号量
    class Semaphore:
        def __init__(self):
            self.messages ={}
        def add(self, key, value):
            self.messages[key] = value
        def fetch(self, key):
            msg = self.messages.get(key, None)
            if msg:
                del self.messages[key]
            return msg
    

    semaphore = Semaphore()
    def assistant(api: DeepSeekAPI, key, other_key):
        @ThreadInterruptUtil.thread_interruptible
        def process(x):
            for output_item in content["output"].split("###"):
                output_item = output_item.strip()
                if output_item and output_item not in x:
                    return f"输出格式错误，缺少{output_item}"
            semaphore.add(key, x[x.find("给另一名助手的消息"):])
            result = toolkit.handle_raw_request(x)
            other_msg = semaphore.fetch(other_key)
            result["tip_from_assistant"] = other_msg if other_msg else "助手还没有发来消息"
            return json.dumps(result)
        ThreadInterruptUtil.start_interruptor()
        api.auto_chat(str(content), processor = process)
    
    ## 助手A
    import threading
    api_A = DeepSeekAPI(path_to_save_checkpoint= f"./checkpoint_{t}_A.json")
    threading.Thread(target=assistant, args=(api_A, "A", "B")).start()
    ## 助手B
    api_B = DeepSeekAPI(path_to_save_checkpoint= f"./checkpoint_{t}_B.json")
    threading.Thread(target=assistant, args=(api_B, "B", "A")).start()