import sys
import sys
import os

from utils.break_point import BreakPoint
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import json
from aiapi import DeepSeekAPI
from utils import ThreadInterruptUtil, StructureParseUtil, JsonUtil
from interact import AIToolkit,ProblemStack
import time
import re

if __name__ == "__main__":
    t = time.strftime("%d-%H-%M", time.localtime())
    
    toolkit = AIToolkit()
    problem_stack = ProblemStack()
    available_tools = toolkit.get_available_tools()
    init_problem = problem_stack.dispatch_command("push 公理应用调用链")
    help = """
    1. 工具的调用格式为:
    TOOLKIT_START{"api": "路由", "body": 参数}TOOLKIT_END
    如 TOOLKIT_START{"api": "/toolkit/list_directory", "body": {"path": "D:/"}}TOOLKIT_END
    1.1 只要你的回答包含TOOLKIT_START和TOOLKIT_END，就会被认为是工具调用 
    1.2.每次只能调用一个工具
    1.3. 过长的返回结果会截断。
    1.4.建议前2次调用query_rag工具，获取新手指南，学习前人在多次实践中总结出来的方法论，以复用。
    """
    task = r"""
    任务类型：持续探索任务，无终止条件
    我有一个项目，项目路径D:\WorkPlace\github\backend_logic_y2_1， 分析其中公理应用的，即消息在组件中的传递过程，或者通俗来说就是从用户输入命令到最终数据结构的变化的调用链，要求：1.持续分析，通过系统分析和关联分析不断深化了解。
    """
    tip = """
    1. （准确性）推理需要使用三段论、贝叶斯推断等形式推理，大前提来自先验知识，小前提为探索过程中的局部结论或直接观察到的现象，并且前提和结论需要带置信度，尽量列举可能的结论。
    2. （准确性）避免使用绝对化表述，如果不是直接观察到的现象，初始置信度应该低于30%，尤其是探索初期，越低越好。如果有新的证据可以慢慢增加置信度，但是不得高于80%。
    3. （知识积累）使用结构化、层次化的形式对知识进行补充、总结。知识的覆盖率需要尽可能广并尽可能准确。
    4. （效率）需要对探索过程（策略、工具等）进行反思复盘。制定后续计划。
    5. （知识积累）持续探索，不断补充和强化知识。
    6. （深度思考） 可以适时使用问题管理命令，通过分解问题，对问题进行深入思考。
    """
    content = {
        "rule": "你好,现在你是一个思维缜密，追求完美，善用工具，小心谨慎到怀疑自己的智能助手, 你可以使用available_tools中的工具，请严格确保**遵从输出格式**，遵从！ ",
        "tip" : tip,
        "task": task,
        "available_tools": available_tools,
        "help": help,
        "output": "### 观察到的现象 ### 分析 ### 推理链  ### 复盘和改进 ### 知识积累 ### 后续计划 ### 本次调用 " ,
        "optional": "项：### 问题管理命令`  功能：管理问题栈，初始问题栈为task中的任务，可以用于push新问题（比如存在一个需要深入验证的矛盾点，或者对当前问题进行分解）和pop栈顶解决的问题  格式： `### 问题管理命令 push <问题>{&&&<问题>}`或者 `### 问题管理命令 pop`",
        "输出格式": "**必须**包含output里的所有项，可以**选择性**包含optional里的项, 注意！可选项要么不加，加的话要服从其格式,否则会提示格式错误",
        }
    problem_stack.add_to_result(content, init_problem)
    output_items = [output_item.strip() for output_item in  re.sub(r"\[.*?\]", "", content["output"]).split("###") if output_item.strip()]
    print(output_items)
    
    def add_tip(result, api_call):
        """
        添加rag工具使用提示
        - result: 结果
        - api_call: api调用
        """
        if "/toolkit/query_rag" not in api_call:
            if AIToolkit.STATISTICS["total_api"]/(AIToolkit.STATISTICS["each_api"].get("/toolkit/query_rag",0)+1)<5:
                result["warning"]="注意：尽量使用/toolkit/query_rag工具来获取相关知识哦"
    @ThreadInterruptUtil.thread_interruptible
    def process(x):
        tip=""
        try:
            #BreakPoint.put_context("primary", x)
            #x = BreakPoint.break_point(tip="process(x);BreakPoint.put_context(\"primary\", x)")
            out_put_dict = out_put_dict = StructureParseUtil.md_specific_title_parse(x, output_items + ["问题管理命令"], "###")
            diff = set(output_items).difference(set(out_put_dict.keys()))
            if diff:
                return f"缺少输出项：{diff}"
            this_invoke = out_put_dict.get("本次调用", "")
                
            
        except Exception as e:
            return f"{str(e)}"
        result = toolkit.handle_raw_request(this_invoke)
        add_tip(result, this_invoke)
        print(list(out_put_dict.keys()))
        # problem操作
        if "问题管理命令" in out_put_dict:
            info = problem_stack.dispatch_command(out_put_dict["问题管理命令"])
            problem_stack.add_to_result(result, info)
            print(problem_stack)
        else:
            problem_stack.add_to_result(result, problem_stack.current_focus())
        return json.dumps(result)
    ThreadInterruptUtil.start_interruptor()
    DeepSeekAPI(path_to_save_checkpoint=f"./checkpoint_{t}_few_shot.json", path_to_load_checkpoint = "checkpoint_14-22-19_chatter.json").auto_chat(str(content), processor = process)
    