## 项目介绍
这个项目最终目的是能够持续训练一个模型，这个模型可以持续学习代码项目，能够基于此代码项目完成问答，甚至是代码生成。
## 背景
现有的大模型的能力非常强大，但是在垂直领域的能力非常有限，所以需要一个能够持续学习的模型，对具体的领域进行学习。这有一些挑战：
- 训练成本
    如果从头开始训练，需要大量的算力和数据，这是一个非常昂贵的事情。我考虑使用deepseek(小的预训练模型)+lora(参数降秩微调)的方式来训练。
- 数据
    直接使用代码作为数据，不仅数据量比较大，可能数据的质量也比较低。受到人类看代码的启发：从一个接口和一个问题出发，沿着“线索(我也叫它切片)”阅读代码，然后由此积累总结，最终达到对整个项目的理解。能不能让AI自己去找出“线索”呢？参考强化学习从和环境的交互中学习，我也可以让AI通过交互产生数据。
- 上下文
    不管是训练阶段（生成数据），还是在推理阶段，上下文对于生成质量都有帮助，RAG(Retrieval Augmented Generation)可以帮助我们实现这一点。
## 架构
### 训练模式


#### 数据来源
1. 提出一个任务/问题（如找到/rest/api/getuser的实现方法）
2. 提供给AI一些交互接口(如查找文件内容，列出文件，获得文件元数据)
3. AI通过交互完成任务，并产生数据
4. 让AI对这次实践做总结和改进
5. 通过4产生的数据，可以：
    - 生成训练数据(经验总结)
    - 存储到向量数据库中
    - 用于优化交互接口
6. 重复1-5
#### 迭代训练
1. 从预训练模型Model[0]开始
2. 用“数据来源”部分产生的数据训练，得到Model[1]
3. Model[1]由于经过了“数据来源”部分的训练，已经具备了“数据来源”部分的能力，所以可以用来生成数据，预期会比Model[0]产生的数据更好
4. 重复2-3
#### 交互(强化学习)
1. 文件系统
    以找到项目/d/project的/rest/api/getuser的实现方法为例，需要提供以下接口：

与文件系统交互的接口 格式统一（统一输入dict,输出str），描述清晰（参数，返回）
3. 交互记录 ：建议在调用层添加操作日志记录，用于后续的强化学习：


## workflow
1. download repo to local
`git clone https://github.com/YoungShrank/AIAgent.git`
2. cd into repo
3. install requirements
4. config the `agent\configs\<agent-type>\xxx.json`
   the agent type can be `summary`, `few-shot-qwen-wo-stack`.
   - `summary`: summary an agent exploration experience
   - `few-shot-qwen-wo-stack`: let the agent excute a task (primarily to explore a software source project)
5. run the agent
   `python agent/ai_agents.py --agent <agent-type> `
6. view the result
   the process is recorded in `agent\configs\<agent-type>\checkpoints` by default, you can set the checkpoint path in the config file.
