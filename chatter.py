import sys
import sys
import os

from utils import ThreadInterruptUtil
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import json
from aiapi import DeepSeekAPI
from interact import AIToolkit
import time
import re
if __name__ == "__main__":
    t = time.strftime("%d-%H-%M", time.localtime())
    content = "你好，我需要你帮助我完成一项任务，这是一个ai自主进行的，通过工具和环境交互的持续探索的任务，但在一切开始之前，我要给你一些建议"
    
    toolkit = AIToolkit()
    available_tools = toolkit.get_available_tools()
    @ThreadInterruptUtil.thread_interruptible
    def process(x):
        print(x)
        _ = input("按任意键继续：")
        with open("input.txt", "r", encoding="utf-8") as f:
            return f.read()
    ThreadInterruptUtil.start_interruptor()
    DeepSeekAPI(path_to_save_checkpoint=f"./checkpoint_{t}_chatter.json").auto_chat(str(content), processor = process)
    