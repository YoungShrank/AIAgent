# Please install OpenAI SDK first: `pip3 install openai`
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from abc import abstractmethod
from openai import OpenAI
import yaml
import json
from typing import Any, Callable, Optional
from utils import BreakPoint, ThreadInterruptUtil, DiffUtils
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)

def get_ai_api(api_name: str = "qwen", **kwargs):
    """
    获取ai api
    """
    if api_name == "deepseek":
        return DeepSeekAPI(**kwargs)
    elif api_name == "qwen":
        return QwenAPI(**kwargs)
    else:
        return QwenAPI(**kwargs)

ANTI_BREAKDOWN_TIPS = [
    "系统监测到你陷入了死磕的境地，回顾一下任务，尝试不同的思路看看呢？",
    "请你复述一下你的任务， 现在阻塞在什么地方了，有没有其他方法解决这个问题，或者暂时放下这个问题，继续思考其他的方法",
    "想一想为什么迟迟没有进展，你需要向目标逼近，不要在原地踏步，想想你的任务，你的目标，想想你这样下去的后果，想想有什么其他可行的方法",
    "你在干什么！！！清醒一点，你的任务是什么？ 不要局限于道路，不要拘泥于细节",
    "自己实在不行的话，就查下rag吧",
    "又卡住了？卡在哪了，你还记得自己要干嘛吗，实在没有思路查下rag吧",
    "一步一步来，深入思考，不要仅凭直觉死磕，另外，多利用rag工具"
]

## AI API 抽象基类
class AbstractAIAPI:
    """
    AI API 抽象基类
    """
    def __init__(
            self,
            with_history: bool = True,
            path_to_save_checkpoint: Optional[str] = "checkpoint.json",
            path_to_load_checkpoint: Optional[str] = None,
            system_content: Optional[str] = None,
            anti_breakdown: bool = False,
            model_args: Optional[dict] = {},
            ):
        """AI API 抽象基类
        Args:
            stream: 是否流式输出
            response: 响应对象
            with_history: 是否保存历史记录
            to_record: 是否记录对话
        Returns:
            None
        """
        # 传入的参数
        self.path_to_save_checkpoint = path_to_save_checkpoint
        self.with_history = with_history
        self.system_content = system_content
        self.model_args = model_args
        # 防止模式崩溃（重复输出）
        self.anti_breakdown = anti_breakdown

        # 记录的参数
        self.response: Optional[Any] = None
        self.history = []
        
        
        # 根据参数初始化
        if path_to_load_checkpoint is not None:
            self.load_check_point(path_to_load_checkpoint)
    
    @abstractmethod
    def single_request(self, messages: list):
        """
        调用api 实现单次请求，并记录response
        Args:
            messages: 聊天记录，格式为[{"role": "user", "content": "你好"}, {"role": "assistant", "content": "你好"}]
        Returns:
            None
        """
        raise NotImplementedError

    def do_anti_breakdown(self, callback: Callable):
        """
        防止模式崩溃（重复输出）在输出后，记录之前调用，如果本次输出内容与上一次相似，则回退重试。
        """
        if not self.anti_breakdown or len(self.history) < 2:
            return True
        this_content = self.get_content()
        last_content = self.peek_history(role="assistant", num=1)[0]["content"]
        last_user_record = self.peek_history(role="user", num=1)[0]
        if DiffUtils.get_similarity_ratio(this_content, last_content) > 0.7:
            logging.info("breakdown detected, retry")
            last_user_record["content"] = ANTI_BREAKDOWN_TIPS.pop(0) + "(注意输出格式不变，还是和原来的规则一致)"
            callback()
            return False
        else:
            return True

    def get_response(self):
        """
        获取响应对象
        """
        return self.response
    
    @abstractmethod
    def get_content(self):
        """
        获取响应内容
        """
        raise NotImplementedError

    def simple_chat(self, content: str):
        """
        简单聊天：发送消息并返回响应内容
        """
        self.chat(content)
        return self.get_content()

    def chat(self, content: str):
        """
        对话
        Args:
            content: 发送内容
        Returns:
            self, 供链式调用
        """
        BreakPoint.register_if_not_exist("load_history", self.load_check_point)
        #BreakPoint.break_point(tip="chat")
        self.record("user", content)
        messages = self.history if self.with_history else [{
            "role": "user",
            "content": content
        }]
        system_message = ([{"role": "system", "content": self.system_content}]if self.system_content else [])
        self.single_request(system_message + messages)
        while not self.do_anti_breakdown(lambda: self.single_request(system_message + messages)):
            pass
        self.record("assistant", self.get_content())
        return self
    
    def auto_chat(self, init: str, processor = lambda x : "继续", end = ""):
        """
        自动对话
        Args:
            init: 初始化消息
            processor: 处理函数，接受当前消息作为参数，返回下一条消息;或者返回 {"message": message, "terminal": "true"|"false"}
            end: 结束标志
        Returns:
            None
        """
        auto_message = init
        while True:
            content = self.simple_chat(auto_message)
            if end and end in content:
                break
            auto_message = processor(content)
            ## 拓展 {"message": auto_message, "terminal": "true"|"false"}
            if isinstance(auto_message, dict):
                terminal = auto_message.get("terminal", "false")
                if terminal == "true":
                    logging.info("terminal is true, break")
                    break
                auto_message = auto_message.get("message", "")
            BreakPoint.put_context("auto_message", auto_message)
            auto_message = BreakPoint.break_point(tip="auto_message = processor(content);", default_value = auto_message)
        return self
    
    def record(self, role: str, content: str):
        """
        记录对话
        - role: 对话角色，可选为"user"或"assistant"
        - content: 对话内容
        """
        self.history.append({"role": role, "content": content})
        if self.path_to_save_checkpoint is not None:
            # 如果指定了保存路径，则保存对话记录
            self.save_check_point(self.path_to_save_checkpoint)
    
    def save_check_point(self, path: str = "checkpoint.json"):
        """
        保存当前对话记录到文件，格式为json
        - path: json文件路径
        """
        with open(path, "w", encoding="utf8") as f:
            json.dump(self.history, f, ensure_ascii=False, indent=4)
    def load_check_point(self, path: str = "checkpoint.json"):
        """
        从文件中加载对话记录，格式为json
        - path: json文件路径
        """
        import json
        with open(path, "r", encoding="utf8") as f:
            self.history = json.load(f)
    def pop_history(self, role: str = 'any', num: int = 1):
        """
        弹出历史记录
        - role: 对话角色，可选为"user"或"assistant", 默认为"any"
        """
        while num > 0 and self.history:
            if role == 'any' or self.history[-1]['role'] == role:
                self.history.pop()
                num -= 1
            else:
                break
        return self
    def peek_history(self, role: str = 'any', num: int = 1):
        """
        查看历史记录
        - role: 对话角色，可选为"user"或"assistant", 默认为"any"
        """
        history = []
        for i in range(len(self.history) - 1, -1, -1):
            if role == 'any' or self.history[i]['role'] == role:
                history.insert(0, self.history[i])
                num -= 1
            if num == 0:
                break
        return history



class OpenAIAPI(AbstractAIAPI):
    """OpenAI兼容API基类"""
    def __init__(self, base_url="", api_key="", yaml_path="", model="", model_args ={}, **kwargs):
        super().__init__(**kwargs)
        # 初始化API配置
        self.api_key = api_key if api_key else self.load_key(yaml_path)
        self.base_url = base_url
        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        self.model = model
        self.model_args = model_args
        logging.info(f"Initialized {self.__class__.__name__} with model:{self.model}")

    def load_key(self, yaml_path: str, key_name: str = ''):
        """
        从yaml文件中读取api key
        - yaml_path: yaml文件路径，内容为 
        ```
        name:api_key
    
        ```
        - key_name: yaml文件中的key名，默认为第一个key
        """
        yaml_file = open(yaml_path, 'r')
        yaml_data = yaml.load(yaml_file, Loader=yaml.FullLoader)
        if key_name == '':
            key_name = list(yaml_data.keys())[0]
        return yaml_data[key_name]

    def single_request(self, messages: list):
        """
        调用api 实现单次请求，并记录response
        Args:
            messages: 聊天记录，格式为[{"role": "user", "content": "你好"}, {"role": "assistant", "content": "你好"}]
        Returns:
            None
        """
        self.response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            **self.model_args
        )
        return self

    def get_content(self) -> str:
        """默认响应内容解析,可以重写"""
        assert self.response is not None
        return self.response.choices[0].message.content
    
    def get_content_from_stream(self):
        """流式响应内容解析"""
        assert self.response is not None
        content = ""
        for chunk in self.response:
            if chunk.choices[0].delta.content:
                content += chunk.choices[0].delta.content
        return content

class DeepSeekAPI(OpenAIAPI):
    """
    DeepSeek API
    """
    # 默认配置
    DEFAULT_BASE_URL = "https://api.deepseek.com"
    DEFAULT_KEY = ""
    DEFAULT_SYSTEM_CONTENT = "You are a helpful assistant."
    MODEL_REASONER = "deepseek-reasoner"
    MODEL_CHAT = "deepseek-chat"
    def __init__(self, base_url = DEFAULT_BASE_URL, api_key = DEFAULT_KEY, yaml_path ="", model = MODEL_REASONER, **kwargs):
        """
        - api_key: api key，默认为None，如果为None，则从yaml文件中读取
        - base_url: api base url，默认为None，如果为None，则使用默认值
        - yaml_path: yaml文件路径，默认为None，如果为None，则使用默认值
        """
        super().__init__(base_url, api_key, yaml_path, model, **kwargs)
        logging.info(f"DeepSeekAPI init with args: base_url:{base_url},model:{model},yaml_path:{yaml_path}, kwargs: {kwargs}")

class QwenAPI(OpenAIAPI):
    """
    """
    # 默认配置
    DEFAULT_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    DEFAULT_KEY = ""
    DEFAULT_SYSTEM_CONTENT = "You are a helpful assistant."
    MODEL_QWEN3_32B = "qwen3-32b"
    def __init__(self, base_url = DEFAULT_BASE_URL, api_key = DEFAULT_KEY, yaml_path ="", model = MODEL_QWEN3_32B, model_args = {"extra_body":{"enable_thinking": True},"stream":True}, **kwargs):
        """
        - api_key: api key，默认为None，如果为None，则从yaml文件中读取
        - base_url: api base url，默认为None，如果为None，则使用默认值
        """
        super().__init__(base_url, api_key, yaml_path, model, model_args, **kwargs)
        logging.info(f"QwenAPI init with args: base_url:{base_url},model:{model},yaml_path:{yaml_path}, kwargs: {kwargs}")
        self.stream_content = ""
    def get_content(self) -> str:
        """千问api默认响应内容解析"""
        stream_content =  self.get_content_from_stream()
        if stream_content:
            self.stream_content = stream_content
        return self.stream_content # 为了可重入
class DeepSeekAPITest:
    """
    DeepSeek API测试
    """
    def test_chat(self):
        api = DeepSeekAPI()
        response = api.chat("你好")
        print(response.get_content())

    def test_reason_wo_history(self):
        api = DeepSeekAPI(with_history=False)
        response = api.chat("我喝了劳大冰红茶")
        print(response.get_content())
        response = api.chat("我喝了什么")
        print(response.get_content())
    def test_reason_with_history(self):
        api = DeepSeekAPI(with_history=True)
        response = api.chat("我喝了劳大冰红茶")
        print(response.get_content())
        response = api.chat("我喝了什么")
        print(response.get_content())
    def test_auto_reason(self):
        api = DeepSeekAPI()
        count = 0
        @ThreadInterruptUtil.thread_interruptible
        def processor(content):
            nonlocal count
            count += 1
            print(f"第{count}次")
            if count > 2:
                return {"message": "我不喜欢这个故事", "terminal": "true"}
            return "继续"
        ThreadInterruptUtil.start_interruptor()
        api.auto_chat("请讲一个故事", processor)
        print(api.get_content())
    
    def test_load_check_point(self):
        api = DeepSeekAPI(path_to_load_checkpoint="../checkpoint_09-19-30_B.json")
        api.history = api.history[:-1]
        print(api.simple_chat("我看不下去了，请你反思"))

class QwenAPITest:
    """
    Qwen API测试
    """
    def test_chat(self):
        api = QwenAPI()
        response = api.chat("你好")
        print(response.get_content())

    def test_reason_wo_history(self):
        api = QwenAPI(with_history=False)
        response = api.chat("我喝了劳大冰红茶")
        print(response.get_content())
        response = api.chat("我喝了什么")
        print(response.get_content())
    def test_reason_with_history(self):
        api = QwenAPI(with_history=True)
        response = api.chat("我喝了劳大冰红茶")
        
        print("response: ",response.get_content())
        print("response: ",response.get_content())
        response = api.chat("我喝了什么")
        print(response.get_content())

if __name__ == "__main__":
    api = QwenAPITest()
    api.test_reason_with_history()


