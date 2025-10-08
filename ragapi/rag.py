from abc import abstractmethod
from re import A
from pinecone import Pinecone, ServerlessSpec
import time
import random
import logging
logging.basicConfig(level=logging.INFO)

def get_rag_api(**kwargs):
    logging.info(f"get_rag_api with args: {kwargs}")
    rag = PineconeRag(**kwargs)
    return rag

class BaseRagApi:
    """
    Base RAG API
    """
    TIME:str = "RAG_ID_TIME"
    RAND_4:str = "RAG_ID_RAND_4"
    RAND_8:str = "RAG_ID_RAND_8"
    def __init__(self, collection_name: str = "ai-assited-develop-ns", **kwargs):
        """
        Base RAG API
        - collection_name: rag 实例(向量记录的集合) 名称 
        """
        self.collection_name = collection_name

    @abstractmethod
    def get_or_create_collection(self):
        """
        获取或创建向量数据库
        """
        raise NotImplementedError
    @abstractmethod
    def delete_collection(self):
        """
        删除向量数据库
        """
        raise NotImplementedError

    @abstractmethod
    def query_text(self, text: str):
        """
        查询向量数据库,返回第一个匹配结果
        """
        raise NotImplementedError
    @abstractmethod
    def upsert_text(self, text: str, _id: str = "", meta: dict = {}):
        """
        更新向量数据库
        Args:
            text: 插入的文本
            _id: 文本id
            meta: 文本元数据
        Returns:
            None
        """
        raise NotImplementedError
    @abstractmethod
    def delete_text(self, _id: str):
        """
        删除向量记录
        Args:
            _id: 文本id
        Returns:
            None
        """
        raise NotImplementedError
    
    def build_structured_id(self, *components, sep = "#"):
        """
        构建结构化id
        Args:
            components: 组成部分
            sep: 分隔符
        Returns:
            返回结果
        """
        mapped_components = []
        for component in components:
            match component:
                case BaseRagApi.TIME:
                    component = time.strftime("%Y-%m-%d-%H:%M:%S", time.localtime())
                case BaseRagApi.RAND_4:
                    component = self._build_rand_4()
                case BaseRagApi.RAND_8:
                    component = self._build_rand_4() + self._build_rand_4()
                case _:
                    component = str(component)
            mapped_components.append(component)
        return sep.join(mapped_components)
    def _build_rand_4(self):
        return str(random.randint(0000, 9999)).zfill(4)




    

    

    
class PineconeConst:
    MODEL_TEXT = "text"
    CHUNK_TEXT = "chunk_text"
    ID = "_id"

    PINECONE_API_KEY = ""
    QUICK_START_INDEX_NAME = "developer-quickstart-py"
    AI_ASSITED_DEVELOP_NS = "ai-assited-develop-ns"

class PineconeRag(BaseRagApi):
    """
    Pinecone RAG
    """

    def __init__(self, api_key: str = PineconeConst.PINECONE_API_KEY, collection_name: str = PineconeConst.QUICK_START_INDEX_NAME, ns: str = PineconeConst.AI_ASSITED_DEVELOP_NS):
        super().__init__(collection_name)
        if not api_key:
            logging.error("Pinecone API key is required.")
            return
        self.pc = Pinecone(api_key=api_key)
        self.api_key = api_key
        self.ns = ns
        self.collection = self.get_or_create_collection()
    
    def get_index(self):
        """
        获取向量数据库
        """
        return self.collection_name
    
    def get_or_create_collection(self):
        return self.init_index(self.collection_name)

    def init_index(self, collection_name):
        """
        初始化向量数据库
        """
        if not self.pc.has_index(collection_name):
            self.pc.create_index_for_model(
                name=collection_name,
                cloud="aws",
                region="us-east-1",
                embed={
                    "model":"llama-text-embed-v2",
                    "field_map":{PineconeConst.MODEL_TEXT: PineconeConst.CHUNK_TEXT}
                }
            )
        return self.pc.Index(collection_name)
    
    def query_top_text(self, text: str, top_k: int, fields: list[str] = [PineconeConst.CHUNK_TEXT]):
        """
        查询向量数据库
        Args:
            text: 匹配条件,文本
            top_k: 返回前k个结果
            fields: 返回的字段
        Returns:
            返回结果
        """
        return self.query({PineconeConst.MODEL_TEXT: text}, top_k, fields)
    def query_text(self, text: str):
        response_data = self.query_top_text(text, top_k=1)
        hits = response_data["result"]["hits"]
        if not hits:
            raise ValueError("No hits found")
        hit = hits[0]
        logging.info(f"_id:{hit['_id']}, score: {hit['_score']}")
        return hit["fields"]["chunk_text"]
        
    def query(self, inputs: dict[str, str], top_k: int, fields: list[str] = [PineconeConst.CHUNK_TEXT]):
        """
        查询向量数据库
        Args:
            inputs: 匹配条件
            top_k: 返回前k个结果
            fields: 返回的字段
        Returns:
            返回结果
            {
                results: {
                    hits : [
                        {
                            _id: "1",
                            _score: 0.9,
                            fields: {
                                chunk_text: "test"
                            }
                        }
                    ]
                },
                usage: {
                    {embed_total_tokens: 7, read_units:1}
                }
            }
        """
        reranked_results = self.collection.search(
            namespace=self.ns,
            query={
                "top_k": top_k,
                "inputs": inputs
            },
            fields=fields
        )
        """            rerank={
                "model": "bge-reranker-v2-m3",
                "top_n": top_k,
                "rank_fields": [PineconeConst.CHUNK_TEXT]
            },"""
        return reranked_results
    def upsert(self, records: list[dict]):
        """
        更新向量数据库
        Args:
            records: 数据，见[data-modeling](https://docs.pinecone.io/guides/index-data/data-modeling)
        Returns:
            None
        """
        self.collection.upsert_records(
            namespace=self.ns,
            records=records
        )
    
    def upsert_text(self, text: str, _id: str = "", meta: dict = {}):
        """
        更新向量数据库
        Args:
            text: 匹配条件,文本
            _id: 文本id
            meta: 文本元数据
        Returns:
            None
        """
        self.upsert([self.build_record(text, _id, meta)])
    
    def build_record(self, text: str, _id: str = "", meta: dict = {}):
        record = {**meta}
        if not _id:
            _id = time.strftime("%Y-%m-%d-%H:%M:%S", time.localtime())
        record[PineconeConst.ID] = _id
        record[PineconeConst.CHUNK_TEXT] = text
        return record


"""
Record upload format
Each record contains an id, values, and optional metadata. The embedding model generates the values from the document text.
"""





## query
query = "Famous historical structures and monuments"

# Pinecone is eventually consistent, so there can be a delay before your upserted records are available to query.



"""

Your Starter plan includes:
Free features
2 GB storage

1M read units and 2M write units per month

Up to 5 serverless indexes

Up to 100 namespaces / index

Unlimited members

Limits
Advanced region selection

Pod-based indexes

Multiple projects and owners

Prometheus metrics and associated integrations

Account security features (RBAC, SSO, Private Link, Audit Logs, IP Restrictions, etc.)
"""


def test_up():
    rag = PineconeRag()
    rag.upsert_text(
        text="### 任务回顾  \n- **核心目标**：分析项目路径 `D:\\WorkPlace\\github\\backend_logic_y2_1` 中 `introduce` 的逻辑功能和项目地位  \n- **关键要求**：  \n  1. 持续探索（无终止条件）  \n  2. 系统分析（架构/逻辑/实现）  \n  3. 关联分析（跨模块验证）  \n- **分析成果**：  \n  1. **逻辑定位**：`introduce` 是命题逻辑的原子引入操作（析取/合取引入）  \n  2. **实现机制**：  \n     - 规则定义：`resource/first-order/rules.txt`（如 `{p} |- p∨q`）  \n     - 执行引擎：`TermConverter.regular_deduce`（语法树转换）  \n     - 环境集成：`Switcher` 状态机 + `Context.assume`（持久化存储）  \n  3. **项目地位**：  \n     - 架构枢纽：连接规则引擎、语法转换和环境管理  \n     - 服务核心：支撑 `/deduce` API 的推理能力  \n  4. **创新设计**：  \n     - 语法树驱动的变量绑定（`regular_fillin`）  \n     - 产生式匹配的状态机（`Switcher.match`）  \n     - 五阶段类型安全验证（`TermAnalyzer`）  \n\n### 工具使用复盘反思  \n**调用统计**：  \n| 工具               | 调用次数 | 主要用途                     | 成功率 |  \n|--------------------|----------|------------------------------|--------|  \n| `list_directory`   | 8        | 项目结构探索                 | 100%   |  \n| `read_file`        | 15       | 核心逻辑分析                 | 100%   |  \n| `search_files`     | 3        | 规则文件定位                 | 100%   |  \n| `find_content`     | 9        | 关键方法定位                 | 88.9%  |  \n| `get_file_info`    | 0        | 未使用                       | -      |  \n\n**成功经验**：  \n1. **三层次验证法**：  \n   ```mermaid\n   graph LR\n       A[语法层] --> B[规则层]\n       B --> C[环境层]\n       C --> D[结论]\n   ```  \n   - 语法层：文件结构/目录扫描  \n   - 规则层：`rules.txt` 内容验证  \n   - 环境层：`Context.assume` 注册逻辑  \n\n2. **动态路径表**：  \n   | 文件               | 路径                                  |  \n   |--------------------|---------------------------------------|  \n   | `rules.txt`        | `resource/first-order/`               |  \n   | `context.py`       | `semantic/`                           |  \n   | `line.py`          | `semantic/`                           |  \n\n3. **术语映射库**：  \n   | 逻辑术语   | 代码映射          | 发现方式      |  \n   |------------|-------------------|---------------|  \n   | introduce  | `regular_deduce`  | 执行链追踪    |  \n   | 类型推导   | `sort_deduce`     | 代码分析      |  \n\n**失败教训**：  \n1. **路径偏差**：  \n   - 误判 `abtree.py` 位置（根目录 vs 语义目录）  \n   - 改进：关键文件前调用 `/toolkit/get_file_info` 验证  \n2. **多工具陷阱**：  \n   - 单次返回多工具调用触发格式错误  \n   - 改进：严格遵守\"单次单工具\"原则  \n3. **第三方库盲区**：  \n   - 未识别 `Structure` 为外部依赖  \n   - 改进：建立常见库映射表（`anytree`, `treelib`）  \n\n**优化方向**：  \n1. **智能预判**：  \n   - 基于文件名预测功能（`.yaml`→配置, `test/`→测试用例）  \n2. **自适应读取**：  \n   - >500行文件：分段读取+精准搜索  \n   - <100行文件：全量读取  \n3. **依赖图谱**：  \n   ```mermaid\n   graph TD\n       A[TermConverter] --> B[ABTree]\n       B --> C[Structure.Tree]\n       D[LogicApi] --> E[RuleSet]\n       E --> A\n       D --> F[TermAnalyzer]\n   ```  \n\n### 基于事实的推理链和知识总结  \n**核心推理链**：  \n1. **定位规则文件**：  \n   - 现象：任务要求分析 `introduce` → 逻辑学中引入操作是推理基础  \n   - 行动：扫描 `resource/` 目录 → 发现 `rules.txt`  \n   - 证据：文件内容包含 `{p} |- p∨q`（析取引入规则）  \n   - 交叉验证：`LogicApi` 初始化需 `rules_path` 参数  \n\n2. **解析执行引擎**：  \n   - 现象：规则需执行引擎支持  \n   - 行动：分析 `LogicApi.deduce` 方法 → 发现调用 `TermConverter.regular_deduce`  \n   - 证据：`regular_deduce` 实现前提验证和结论生成（文本匹配+模板填充）  \n   - 交叉验证：`ruler.py` 中 `RuleSet` 仅为规则容器  \n\n3. **环境注册机制**：  \n   - 现象：新命题需集成到环境  \n   - 行动：追踪 `switch_line` 调用 → 定位 `Switcher` 状态机和 `Context.assume`  \n   - 证据：`Switcher` 匹配 `<assume>` 分支调用 `env.assume()`  \n   - 交叉验证：`assume` 方法将命题加入假设列表  \n\n4. **能力边界验证**：  \n   - 现象：预定义函数含量词（`∃`）但规则文件无量词规则  \n   - 行动：扫描语法文件 `grammar.py` → 无量词定义  \n   - 证据：`TermAnalyzer` 将函数展开为硬编码量词表达式  \n   - 结论：项目为命题逻辑引擎，量词非原生支持  \n\n**知识总结**：  \n1. **项目本质**：  \n   - 命题逻辑推理引擎（非通用一阶逻辑）  \n   - 能力边界：完整命题逻辑 + 预定义函数扩展  \n\n2. **架构创新**：  \n   | 模块            | 创新点                      | 技术价值               |  \n   |-----------------|-----------------------------|------------------------|  \n   | `TermConverter` | 语法树变量绑定              | 精确的术语实例化       |  \n   | `Switcher`      | 产生式驱动的状态机          | 环境变迁的可控管理     |  \n   | `TermAnalyzer`  | 五阶段类型推导              | 逻辑安全性的基石       |  \n\n3. **工程哲学**：  \n   - 语法优先：ABTree 统一表示规则/命题  \n   - 关注点分离：规则存储（`RuleSet`）与执行（`TermConverter`）解耦  \n   - 渐进增强：通过预定义函数实现有限高阶逻辑  \n\n### 给新人的指导  \n**探索心法**：  \n1. **三阶定位法**：  \n   ```mermaid\n   graph TB\n       A[What] -->|功能| B[术语映射]\n       B -->|定位| C[代码实体]\n       D[Where] -->|位置| E[路径索引表]\n       F[How] -->|实现| G[执行链追踪]\n   ```  \n2. **动态建档**：  \n   - 路径表（文件位置）  \n   - 术语表（逻辑→代码映射）  \n   - 调用表（模块依赖关系）  \n\n**避坑指南**：  \n1. **路径陷阱**：  \n   - 优先使用 `list_directory` 扫描再精准定位  \n   - 关键路径调用 `/toolkit/get_file_info` 验证  \n2. **工具协议**：  \n   - 严格单行紧凑格式：`TOOLKIT_START{...}TOOLKIT_END`  \n   - 避免换行/缩进破坏 JSON 解析  \n3. **认知偏差**：  \n   - 第三方库：遇未定义类先假设外部依赖  \n   - 能力边界：通过语法文件验证系统极限  \n\n**速查表**：  \n| 关键概念       | 定位线索                     | 典型实现文件          |  \n|----------------|------------------------------|-----------------------|  \n| 引入规则       | `resource/first-order/`      | `rules.txt`           |  \n| 规则执行       | `regular_deduce` 关键词      | `convert.py`          |  \n| 环境注册       | `assume` 方法                | `context.py`          |  \n| 状态机         | `match production` 结构      | `line.py`             |  \n| 类型安全       | `sort_deduce` 方法           | `line.py`             |  \n\n**进阶建议**：  \n1. **性能优化**：  \n   - 在 `totext()` 中添加结果缓存  \n   - 分析 `basiccopy` 的轻量化替代方案  \n2. **高阶扩展**：  \n   - 扩展 `grammar.py` 支持量词语法  \n   - 添加 `∀/∃` 规则到 `rules.txt`  \n3. **测试覆盖**：  \n   - 在 `test/` 中增加复杂引入场景用例  \n   - 构建错误规则鲁棒性测试  \n\n> 终极心法：保持\"语法→规则→环境\"的层级验证逻辑，建立动态知识图谱，让每个工具调用都成为推理链的严谨注脚。",
        _id=rag.build_structured_id(BaseRagApi.TIME, "logic")
        )
def test_search():
    query = "logicy0是什么"
    rag = PineconeRag()
    results = rag.query_text(query)
    print(results)
def test_delete():
    rag = PineconeRag()
    rag.delete_text("2025-09-21-14:27:43#logic")
if __name__ == "__main__":
    #test_up()
    test_search()


    # print(rag.query(query, 3, fields=[RagApi.TEXT, RagApi.EMBEDDING]))