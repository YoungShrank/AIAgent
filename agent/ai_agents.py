import os
import sys
## 添加当前目录到系统路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import json
from datetime import datetime
import time
from aiapi import get_ai_api
from ragapi import BaseRagApi, get_rag_api
from interact import AIToolkit, ProblemStack
from utils import ThreadInterruptUtil, BreakPoint, StructureParseUtil, JsonUtil, ToolMetaParser
import logging
logging.basicConfig(level=logging.INFO)
class Listener:
    """
    监听器接口
    """
    def filter(self, event):
        """
        过滤事件
        - event: 事件对象
            - name: 事件名称
        """
        return event is not None
    def on_event(self, event):
        """
        事件发生时调用
        - event: 事件对象
            - name: 事件名称
            .... (key: value)
        """
        if self.filter(event):
            self.handle(event)

    def handle(self, event):
        """
        处理事件
        """
        pass

class CommonListenr(Listener):
    """
    通用监听器
    """
    def __init__(self, events:list, callback):
        self._callback = callback
        self._events = events
        logging.info(f"注册监听器：{self._events}")
    
    def filter(self, event):
        """
        过滤事件
        - event: 事件对象
            - name: 事件名称
        """
        return event.get("name") in self._events

    def handle(self, event):
        """
        事件发生时调用
        - event: 事件对象
            - name: 事件名称
          .... (key: value)
        """
        self._callback(event)


class ListenerUtil:

    @staticmethod
    def get(listener_name: str):
        """
        获取监听器
        """
        ListenerUtil.init_listeners()
        return ListenerUtil.listeners.get(listener_name)
    @staticmethod
    def check(out_put_dict: dict, items: list):
        item_names = [item.get("name") for item in items if item.get("type") == "必选项"]
        diff = set(item_names).difference(set(out_put_dict.keys()))
        if diff:
            rectify_dict = {} # 检查是不是 多加了什么字符 比如 分析 写成 *分析*
            for expect_key in diff:
                for actual_key in out_put_dict.keys():
                    if expect_key in actual_key:
                        rectify_dict[expect_key] = actual_key
                        break
            if rectify_dict:
                rectify = " ".join([f"{v} 应该写成 {k};" for k, v in rectify_dict.items()])
                raise Exception(f"缺少必选项：{diff}，请检查是否有多余的字符，如{rectify}")
            raise Exception(f"缺少必选项：{diff}")
    @staticmethod
    def handle_problem_stack(out_put_dict, result, problem_stack):
        """
        处理问题栈
        """
        if "问题管理命令" in out_put_dict:
            info = problem_stack.dispatch_command(out_put_dict["问题管理命令"])
            problem_stack.add_to_result(result, info)
            print(problem_stack)
        else:
            problem_stack.add_to_result(result, problem_stack.current_focus())
    @staticmethod
    def handle_reply(reply: dict, api_call:str):
        """
        添加rag工具使用提示
        - result: 结果
        - api_call: api调用
        """
        if "/toolkit/query_rag" not in api_call:
            if AIToolkit.STATISTICS["total_api"]/(AIToolkit.STATISTICS["each_api"].get("/toolkit/query_rag",0)+1)<5:
                reply["强烈警告"]="必须保持1/5的频率使用/toolkit/query_rag工具来获取问题相关背景，或者新手指南"
    @staticmethod
    def handle_out_dict_by_funcall(out_put_dict: dict, aitoolkit:AIToolkit, reply:dict):
        """
        out_put_dict 中的 本次调用
        """
        this_invoke = out_put_dict.get("本次调用", "")
        logging.info(f"本次调用：{this_invoke}")
        reply.clear()
        reply.update(aitoolkit.handle_raw_request(this_invoke))
        logging.info(f"回复：{reply.keys()}")
    
    @staticmethod
    def handle_out_dict_by_user(out_put_dict: dict, rag:BaseRagApi, output_items, is_slice):
        """
        用户处理：输出到控制台，然后从控制器中获取输入
        """
        if not is_slice:
            out_put_dict = {"full-output" : "\n".join(f"### { key}:\n{value}" for key, value in out_put_dict.items())}
        for key, value in out_put_dict.items():
            print(f"==========  {key}  =========")
            print(value)
            isok = input("是否加入知识库y/n:")
            if isok == "y":
                logging.info(f"加入知识库：{value[0:20]}...")
                text = value
                # output_items = [{name:key, _en:en_key}]
                en_key = [item.get("_en") for item in output_items if item.get("name") == key][0] if is_slice else key
                _id = rag.build_structured_id(en_key, BaseRagApi.TIME, BaseRagApi.RAND_8)
                rag.upsert_text(text, _id)
                
        



    @staticmethod
    def handle_initial_stack(problem_stack, command):
        """
        处理初始问题栈
        """
        logging.info(f"初始问题栈：{command}")
        if command:
            problem_stack.dispatch_command(command)
    @staticmethod
    def build_listener(event, callback):
        return CommonListenr([event], callback)

    @classmethod
    def init_listeners(cls):
        if hasattr(cls, "listeners"):
            return
        cls.listeners = {
            "out_put_dict_checker": ListenerUtil.build_listener("out_put_dict", lambda event: ListenerUtil.check(event["out_put_dict"], event["items"])),
            "problem_stack_handler": ListenerUtil.build_listener("problem_stack", lambda event: ListenerUtil.handle_problem_stack(event["out_put_dict"], event["result"], event["problem_stack"])),
            "tip_adder": ListenerUtil.build_listener("reply", lambda event: ListenerUtil.handle_reply(event["reply"], event["api_call"])),
            "initial_stack_handler": ListenerUtil.build_listener("init_stack", lambda event: ListenerUtil.handle_initial_stack(event["problem_stack"], event["command"])),
            "handle_out_dict_by_funcall": ListenerUtil.build_listener("reply_to_out_put_dict", lambda event: ListenerUtil.handle_out_dict_by_funcall(event["out_put_dict"], event["aitoolkit"], event["reply"])),
            "handle_out_dict_by_user": ListenerUtil.build_listener("reply_to_out_put_dict", lambda event: ListenerUtil.handle_out_dict_by_user(event["out_put_dict"], event["rag"], event["output_items"], event["is_slice"])),
        }


class BaseAIAgent:
    """
    抽象AI代理类
    """

    def __init__(self, config_path: str):
        """
        初始化AI代理
        """
        self._listeners = []
        self._config: AgentConfig = AgentConfig()
        self._config.load(config_path)
        logging.info(f"初始化监听器:{self._config.listeners}")
        for listener in self._config.listeners:
            instance =  ListenerUtil.get(listener)
            logging.info(f"监听器名：{listener}.监听器实例：{instance}")
            if instance:
                self.register_listener(instance)
        self.terminal_strategy = TerminalStratey(**self._config.terminal_strategy)
        self.reply = {}
        self.rag = get_rag_api(**self._config.summary_rag_config)
    
    def register_listener(self, listener: Listener):
        """
        注册监听器
        """
        self._listeners.append(listener)

    def unregister_listener(self, listener: Listener):
        """
        取消注册监听器
        """
        self._listeners.remove(listener)

    def notify_listeners(self, event):
        """
        通知所有监听器
        """
        logging.info(f"通知事件：{event.get('name')}")
        for listener in self._listeners:
            listener.on_event(event)
    
    def _build_content(self):
        """
        构建第一次对话内容
        """
        content = {
            "rule": self._config.rule,
            "task": self._config.task,
            "tip": self._config.tip,
            "help": self._config.help,
            "available_tools": self.aitoolkit.get_available_tools() if self._config.enable_tools else {},
            "output_items": [{k:v for k, v in item.items() if not str(k).startswith("_")} for item in self._config.output_items],
            "输出格式": "### <必选项> <项内容> ... ### <必选项> <项内容> (可选 ### <可选项> <项内容>...)"
        }
        keys = list(content.keys())
        for key in keys:
            if not content[key]:
                del content[key]
        self.notify("problem_stack", out_put_dict={"问题管理命令":"nop"}, problem_stack=self.problem_stack, result=content)
        return str(content)
        

    def run(self):
        """
        执行AI代理,模板方法
        """
        self.notify("start")
        aitoolkit = self.aitoolkit = AIToolkit(**self._config.aitoolkit)
        problem_stack = self.problem_stack = ProblemStack()
        self.notify("init_stack", problem_stack=problem_stack, command=self._config.initial_command)
        aiapi = self.aiapi = get_ai_api(api_name = self._config.model,**self._config.base_model_config)
        ThreadInterruptUtil.start_interruptor()
        def process(x):
            try:
                # 判断是否终止
                if self.terminal_strategy.is_terminal(self):
                    return {"terminal": "true"}
                self.notify("process", x=x)
                out_put_dict = out_put_dict = StructureParseUtil.md_specific_title_parse(x, self._config.item_names, "###")
                self.notify("out_put_dict", out_put_dict=out_put_dict, items = self._config.output_items)
                this_invoke = out_put_dict.get("本次调用", "")
                self.notify("reply_to_out_put_dict", out_put_dict = out_put_dict, reply = self.reply, aitoolkit = aitoolkit, rag = self.rag, output_items = self._config.output_items, is_slice = self._config.is_slice)
                if self.terminal_strategy.is_terminal(self):
                    return {"terminal": "true"}
            except Exception as e:
                return f"{str(e)}"
            self.notify("reply", reply=self.reply, api_call=this_invoke)
            # problem操作
            self.notify("problem_stack", out_put_dict=out_put_dict, problem_stack=problem_stack, result=self.reply)
            return json.dumps(self.reply)
        content = self._build_content()
        aiapi.auto_chat(str(content), processor = process)
        self.notify("end")

    def notify(self, event_name, **kwargs):
        """
        通知事件
        """
        event = {"name": event_name}
        event.update(kwargs)
        self.notify_listeners(event)

        

class AgentConfig:
    """
    ai代理配置
    - name: 代理名称
    - description: 代理描述
    - fewshot: 预置对话
    - path_to_load_checkpoint: 加载检查点路径
    - path_to_save_checkpoint: 保存检查点路径
    - terminal_strategy: 终止策略
        - max_turns: 最大轮次
    - output_items:
        - name: 输出项名称
        - description: 输出项描述
        - type: 输出项类型
    - rule: 规则
    - task: 任务
    - tip: 提示
    - help: 帮助
    - listeners: 监听器
    - aitoolkit: ai工具箱配置
        - collection_name: rag名称
    - summary_rag_config: 总结存储rag配置
        - collection_name: rag名称
    - enable_tools: 是否启用工具
    """
    def __init__(self):
        """
        初始化配置
        """
        self.name = ""
        self.model = "qwen"
        self.time = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self.checkpoint_dir = ""
        self.description = ""
        self.fewshot = ""
        self.terminal_strategy = {"strategys": ["turn"], "max_turns": 100}
        self.output_items = []
        self.rule = ""
        self.task = ""
        self.tip = ""
        self.help = ""
        self.item_names = [item.get("name") for item in self.output_items]
        self.path_to_load_checkpoint = None
        self.path_to_save_checkpoint = ""
        self.listeners = []
        self.initial_command = None
        self.aitoolkit = {}
        self.base_model_config = {}
        self.summary_rag_config = {}
        self.enable_tools = True
        self.is_slice = False
    
    def load(self, path):
        """
        从文件加载配置
        """
        logging.info(f"加载配置：{path}")
        json_obj = json.load(open(path, "r", encoding="utf-8"))
        self.solve_paths(json_obj, "rule", "task", "tip", "help")
        logging.info(f"配置：{json_obj}")
        self.name = json_obj.get("name", "")
        self.checkpoint_dir = json_obj.get("checkpoint_dir", "")
        self.description = json_obj.get("description", "")
        self.fewshot = json_obj.get("fewshot", "")
        self.terminal_strategy = json_obj.get("terminal_strategy", {"strategys": ["turn"], "max_turns": 100})
        self.output_items = json_obj.get("output_items", [])
        self.rule = json_obj.get("rule", "")
        self.task = json_obj.get("task", "")
        self.tip = json_obj.get("tip", "")
        self.help = json_obj.get("help", "")
        self.path_to_load_checkpoint = json_obj.get("path_to_load_checkpoint", None)
        self.path_to_save_checkpoint = json_obj.get("path_to_save_checkpoint", f"{self.checkpoint_dir}/checkponit_{self.name}_{self.time}.json")
        self.listeners = json_obj.get("listeners", [])
        self.initial_command = json_obj.get("initial_command", None)
        self.model = json_obj.get("model", "qwen")
        self.aitoolkit = json_obj.get("aitoolkit", {})
        self.summary_rag_config = json_obj.get("summary_rag_config", {})
        self.enable_tools = json_obj.get("enable_tools", True)
        self.is_slice = json_obj.get("is_slice", False)
        self.base_model_config = {
            "path_to_save_checkpoint": self.path_to_save_checkpoint,
            "path_to_load_checkpoint": self.path_to_load_checkpoint
        }
        self.base_model_config.update(json_obj.get("base_model_config", {}))
        self.item_names = [item.get("name") for item in self.output_items]
        logging.info(f"配置：{self.__dict__}")

    
    def solve_paths(self, json_obj, *keys):
        """
        解决路径,如果key对应的值是文件路径，读取文件内容
        """
        for key in keys:
            if key in json_obj:
                if os.path.isfile(json_obj[key]):
                    json_obj[key] = open(json_obj[key], "r", encoding="utf-8").read()
        return json_obj


class TerminalStratey:
    """
    终止策略
    """
    def __init__(self, **args):
        """
        """
        self.max_turns = args.get("max_turns", 100)
        self.times = args.get("times", 2)
        strategys = args.get("strategys", ["turn"])
        self.terminal_calls = [getattr(self, f"is_terminal_by_{strategy}") for strategy in strategys]
    def is_terminal(self, agent: BaseAIAgent):
        """
        是否终止
        """
        if ThreadInterruptUtil.is_interrupted():
            return True
        for call in self.terminal_calls:
            if call(agent):
                return True
        return False
    
    def is_terminal_by_stack(self, agent: BaseAIAgent):
        """
        是否终止
        """
        return agent.problem_stack.is_empty()
    
    def is_terminal_by_turn(self, agent: BaseAIAgent):
        """
        是否终止
        """
        return len(agent.aiapi.history) >= self.max_turns
    
    def is_terminal_by_times(self, agent: BaseAIAgent):
        """
        是否终止
        """
        self.times -= 1
        return self.times <= 0

        

def get_fewshot_agent():
    """
    获取预置代理
    """
    agent = BaseAIAgent(r"D:\WorkPlace\github\AIAgent\agent\configs\fewshot\fewshot.json")
    return agent
def get_qwen_fewshot_wo_stack_agent():
    """
    获取预置代理
    """
    agent = BaseAIAgent(r"D:\WorkPlace\github\AIAgent\agent\configs\few-shot-qwen-wo-stack\fewshot.json")
    return agent

def get_summary_agent():
    """
    获取预置代理
    """
    agent = BaseAIAgent(r"D:\WorkPlace\github\AIAgent\agent\configs\summary\summary.json")
    return agent

if __name__ == "__main__":
    # 控制台运行 ai_agent.py (--agent | -a) fewshot 或者 
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", "-a", type=str, default="fewshot", help="代理名称(fewshot|summary|qwen_fewshot_wo_stack)", choices=["fewshot", "summary", "qwen_fewshot_wo_stack"])
    args = parser.parse_args()
    agent_dict = {
        "fewshot": get_fewshot_agent,
        "summary": get_summary_agent,
        "qwen_fewshot_wo_stack": get_qwen_fewshot_wo_stack_agent
    }
    agent = agent_dict[args.agent]()
    agent.run()