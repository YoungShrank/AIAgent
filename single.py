import sys
import os

from utils.break_point import BreakPoint
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import json
from aiapi import DeepSeekAPI
from utils import ThreadInterruptUtil, StructureParseUtil
from interact import AIToolkit
import time
import re
if __name__ == "__main__":
    t = time.strftime("%d-%H-%M", time.localtime())
    
    toolkit = AIToolkit()
    available_tools = toolkit.get_available_tools()
    help = """
    1. 工具的调用格式为:
    TOOLKIT_START{"api": "路由", "body": 参数}TOOLKIT_END
    如 TOOLKIT_START{"api": "/toolkit/list_directory", "body": {"path": "D:/"}}TOOLKIT_END
    注意 1.只要你的回答包含TOOLKIT_START和TOOLKIT_END，就会被认为是工具调用 2.每次只能调用一个工具3. 过长的返回结果会截断。
    4.建议前3次（因一次学习到的经验有局限性，多学习前人经验啊，3次也不嫌多）调用query_rag工具，获取新手指南(可以直接搜”新手指南“)，学习前人在多次实践中总结出来的方法论，以复用。避免因经验不足踩坑或者夜郎自大。总之要谦虚谨慎，不急不躁，开放包容，不断优化。
    """
    task = r"""
    任务类型：持续探索任务，无终止条件
    我有一个项目，项目路径D:\WorkPlace\github\backend_logic_y2_1， 分析其中类型推断的规则，要求：1.持续分析，通过系统分析和关联分析不断深化了解
    在一切开始前，请你谈谈对AI幻觉的规避措施。
    """
    content = {
        "rule": "你好,现在你是一个思维缜密，追求完美，善用工具，小心谨慎到怀疑自己的智能助手, 你可以使用available_tools中的工具，请严格确保**输出格式和output**一致，一致！，其中，证据链需要事实列举和推理步骤，从基本事实如调用工具的返回结果出发一步步严格推导，，并且需要交叉验证，结论包含新结论和纠偏，不使用绝对化表述，尽可能列举可能",
        "task": task,
        "available_tools": available_tools,
        "help": help,
        "output": "### 观察到的现象  ### 分析 ### 证据链和推理  ### 可能列举与置信度 ### 工具使用复盘反思 ### 后续计划 ### 本次调用 "  
        }
    output_items = [output_item.strip() for output_item in content["output"].split("###") if output_item.strip()]
    

    @ThreadInterruptUtil.thread_interruptible
    def process(x):
        tip=""
        try:
            #BreakPoint.put_context("primary", x)
            #x = BreakPoint.break_point(tip="process(x);BreakPoint.put_context(\"primary\", x)")
            out_put_dict = StructureParseUtil.md_specific_title_parse(x, output_items, "###")
            if out_put_dict.get("本次调用", "") !="/toolkit/query_rag":
                if(AIToolkit.STATISTICS["total_api"])/(AIToolkit.STATISTICS["each_api"].get("/toolkit/query_rag",0)+1)<5:
                    tip="注意：尽量使用/toolkit/query_rag工具来获取相关知识哦"
        except Exception as e:
            return f"{str(e)}"
        result = toolkit.handle_raw_request(out_put_dict.get("本次调用", ""))
        if  tip:result["warning"]=tip
        return json.dumps(result)
    ThreadInterruptUtil.start_interruptor()
    DeepSeekAPI(path_to_save_checkpoint=f"./checkpoint_{t}_single.json").auto_chat(str(content), processor = process)
    