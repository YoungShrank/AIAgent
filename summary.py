import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import json
from aiapi import DeepSeekAPI
from utils import ThreadInterruptUtil, StructureParseUtil
from interact import AIToolkit
import time
import re
from ragapi import PineconeRag
if __name__ == "__main__":
    lt = time.localtime()
    t = time.strftime("%Y-%m-%d-%H:%M:%S", lt)
    t2 = time.strftime("%Y-%m-%d-%H_%M_%S", lt)
    toolkit = AIToolkit()
    content = {
        "rule": "好了，现在请你最后对本次任务做总结复盘，输出格式和output一致",
        "output": "### 任务回顾 ### 工具使用复盘反思 ### 结构化知识总结 ### 给新人的指导"  
        }
    output_items = [output_item.strip() for output_item in content["output"].split("###") if output_item.strip()]
    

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
    
    rag = PineconeRag()

    @ThreadInterruptUtil.thread_interruptible
    def process(x):
        try:
            out_put_dict = StructureParseUtil.md_specific_title_parse(x, output_items, "###")
        except Exception as e:
            return f"{str(e)}"
        result = input(f"{x}\n请人工审查和回复：")
        if not result.strip():
            open(f"./summary-{t2}.txt", "a", encoding="utf8").write(f"{x}\n")
            result = input(f"是否加入到知识库？（y/n）：")
            if result.strip() == "y":
                for k, v in out_put_dict.items():
                    rag.upsert_text(text=v,
                    _id = rag.build_structured_id(t, PineconeRag.RAND_8, "logic")
                    )
            raise KeyboardInterrupt("结束")
        return json.dumps(result)
    ThreadInterruptUtil.start_interruptor()
    # checkpoint_10-01-35_single.json
    aiapi = DeepSeekAPI(
        path_to_load_checkpoint = "./checkpoint_21-17-43_few_shot.json",
        path_to_save_checkpoint=f"./checkpoint_{t2}_summary.json"
        ).auto_chat(str(content), processor = process)
    