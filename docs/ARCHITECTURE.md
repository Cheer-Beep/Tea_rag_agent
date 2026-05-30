# ARCHITECTURE.md

# 技术架构设计文档

---

## 一、文档概述

### 1.1 目的
本文档定义“茶语·Agent + RAG”项目的完整技术架构，包括总体设计、模块划分、数据流、接口契约、部署方案，作为开发、测试、部署的唯一技术基准。

### 1.2 设计原则
- **无状态服务**：Agent 本身不持有状态，所有会话上下文外挂至 Checkpointer + ChromaDB。
- **可插拔工具**：每个工具独立封装，符合 LangChain Tool 接口，新增工具只需注册即可。
- **LLM 可替换**：通过工厂模式 + 环境变量切换阿里云百炼 / Ollama，不改业务逻辑。
- **检索管线可配置**：混合检索权重、重排序模型均可在配置文件中调整。
- **ReAct 严格遵循**：Agent 所有推理过程遵循“思考→行动→观察→再思考”循环。

---

## 二、总体架构

### 2.1 架构分层图

```
┌─────────────────────────────────────────┐
│            展示层 (Presentation)          │
│  Streamlit (原型) → HTML + Vanilla JS    │
│  快捷入口: 按钮 / 选择卡片               │
└─────────────────┬───────────────────────┘
                  │ HTTP POST /chat
┌─────────────────▼───────────────────────┐
│            接口层 (API Gateway)          │
│  FastAPI                                 │
│  ├ POST /chat         对话主接口         │
│  ├ GET  /history       用户对话历史      │
│  ├ GET  /notes         用户品鉴笔记      │
│  └ GET  /health        健康检查           │
└─────────────────┬───────────────────────┘
                  │
┌─────────────────▼───────────────────────┐
│           智能体层 (Agent Layer)          │
│  LangChain ReAct Agent + LangGraph       │
│  ├ 意图识别与路由                        │
│  ├ 槽位提取 (Function Calling)           │
│  ├ 工具调度 (6个工具)                    │
│  ├ ReAct 循环控制                        │
│  └ 记忆管理 (LangGraph Checkpointer)     │
└───┬───────┬───────┬───────┬─────────────┘
    │       │       │       │
    ▼       ▼       ▼       ▼
┌───▼──┐┌──▼───┐┌──▼───┐┌──▼─────────────┐
│ 检索 ││ MCP  ││ 本地 ││ 外部服务         │
│ 管线 ││ 工具 ││ 逻辑 ││ 阿里云百炼 LLM   │
│      ││      ││      ││ Ollama (备用)    │
└──┬───┘└──┬───┘└──┬───┘└────────────────┘
   │       │       │
   ▼       ▼       ▼
┌──▼───────▼───────▼──────────────────────┐
│            数据层 (Data)                 │
│  ChromaDB                                │
│  ├ Collection: tea_knowledge (知识向量)  │
│  ├ Collection: user_preferences (偏好)   │
│  └ Collection: tasting_notes (品鉴笔记)  │
│  SQLite: checkpoints.db (对话历史)       │
└─────────────────────────────────────────┘
```

### 2.2 技术栈明细

| 层次 | 技术 | 版本 | 说明 |
|:---|:---|:---|:---|
| 前端原型 | Streamlit | ≥1.28 | 快速验证对话交互 |
| 最终前端 | HTML + Vanilla JS | - | 暗黑主题聊天 UI + 侧边栏 + Markdown 渲染 |
| API 层 | FastAPI | ≥0.136 | 9 个端点 + Swagger `/docs` |
| Agent 框架 | LangChain | ≥1.3 | ReAct Agent 编排 |
| 状态管理 | LangGraph | ≥1.2 | 多轮复杂交互 + Checkpointer |
| LLM 主 | 阿里云百炼 (DashScope) | - | `qwen3.7-max` |
| LLM 备 | Ollama | - | 本地 `qwen3:4b`，环境切换 |
| Embedding | Ollama `qwen3-embedding:0.6b`（备：阿里云百炼） | - | 本地免费，1024 维，工厂模式切换 |
| 向量库 | ChromaDB | ≥1.5 | HNSW 索引 |
| 关键词检索 | rank_bm25 | ≥0.2.2 | BM25 算法 |
| 重排序 | sentence-transformers | ≥5.5 | `bge-reranker-base`（离线部署） |
| 记忆持久化 | SQLite (LangGraph SqliteSaver) | - | WAL 模式 + busy_timeout |
| 外部服务 | 高德 API（天气+POI）/ Tavily 联网搜索 | - | 通过 httpx 直连 |
| 部署 | 阿里云 ECS (2C4G) + Nginx + uvicorn + systemd | - | 公网可访问 |

---

## 三、项目目录结构

```
tea-rag-agent/
├── main.py                       # 应用入口，重导出 app.main:app 供 uvicorn 启动
├── pyproject.toml                # uv 项目配置与依赖声明
├── uv.lock                       # uv 依赖版本锁定文件
├── nginx.conf                    # Nginx 静态分离 + API 反向代理配置
├── .env.example                  # 环境变量模板（复制为 .env 后填入真实 Key）
│
├── app/
│   ├── __init__.py               # 应用包入口
│   ├── main.py                   # FastAPI 应用（9 个 RESTful 端点，含 CORS 与线程池）
│   ├── agent/                    # Agent 编排层
│   │   ├── __init__.py
│   │   ├── react_loop.py         # ReAct 循环核心：agent_node + tool_node + 条件边
│   │   ├── startup_check.py      # 启动自检：ChromaDB 非空 + API Key 配置验证
│   │   └── state.py              # AgentState 类型定义（messages/slots/scene）
│   ├── tools/                    # Agent 工具层（6 个 LangChain Tool）
│   │   ├── __init__.py           # ALL_TOOLS 注册列表
│   │   ├── brewing.py            # S1 冲泡引导：混合检索 + BM25 权重 0.6
│   │   ├── knowledge.py          # S3 茶知识问答：本地 ChromaDB + Tavily 联网兜底
│   │   ├── weather.py            # S4 天气推荐：高德天气 API → 天气-茶饮映射
│   │   ├── teahouse.py           # S5 茶馆搜索：高德 POI 搜索，返回名称+地址+距离
│   │   ├── daily_tea.py          # S6 每日一茶：本地 JSON 懒加载 + 随机轮换
│   │   └── tasting.py            # S8 品鉴引导：LLM 生成结构化笔记 + ChromaDB 存储
│   ├── retrieval/                # RAG 检索管线
│   │   ├── __init__.py           # get_reranker() 全局单例（1.1GB 模型只加载一次）
│   │   ├── hybrid_retriever.py   # 稠密向量 + BM25 双路检索 + RRF 排名融合
│   │   ├── kb_service.py         # 知识库统一服务（含 get_kb_service() 单例）
│   │   └── reranker.py           # CrossEncoder 重排序（bge-reranker-base 离线部署）
│   ├── memory/                   # Agent 记忆持久化
│   │   ├── __init__.py
│   │   └── checkpointer.py       # SqliteSaver：WAL 模式 + busy_timeout 5s
│   ├── llm/                      # LLM 与 Embedding
│   │   ├── __init__.py
│   │   └── factory.py            # LLM + Embedding 工厂（阿里云百炼 / Ollama 切换）
│   ├── utils/                    # 基础工具包
│   │   ├── __init__.py
│   │   ├── config.py             # 环境变量统一读取（.env → Python 配置）
│   │   ├── logger.py             # 统一日志输出（禁止 print() 调试）
│   │   ├── paths.py              # 项目根目录定位 + 绝对路径转换
│   │   └── prompt_loader.py      # 系统提示词加载（app/prompts/ 目录）
│   └── prompts/
│       └── system_prompt.txt     # 茶语人设 + 安全约束 + 三档用户分层策略
│
├── frontend/
│   ├── index.html                # 聊天界面（165 行）：欢迎页 6 宫格 → 紧凑芯片
│   ├── style.css                 # 暗黑主题样式（206 行）：Tailwind + 自定义动效
│   ├── app.js                    # 交互逻辑（458 行）：API 调用 + Markdown 渲染 + 会话管理
│   └── streamlit_app.py          # Streamlit 原型（保留，展示原型→工程化演进路径）
│
├── data/
│   ├── processed/                # 知识库源文档（157 文件 / 1235 向量分块）
│   │   ├── basics/               # 六大茶类详解（7 MD + 13 国标 PDF）
│   │   ├── brewing/              # 全茶类冲泡参数表（6 MD）
│   │   ├── culture/              # 茶文化/茶道/茶历史（22 文件：MD/TXT/DOCX/PDF）
│   │   ├── flavor/               # 风味术语词典 + 品鉴指南（3 MD）
│   │   ├── wikipedia/            # 维基百科茶类词条（106 MD，CC BY-SA 4.0）
│   │   └── configs/              # JSON 配置（不入向量库，工具直接读取）
│   │       ├── daily_tea.json    # 每日一茶推荐数据（8 款）
│   │       ├── tool_matching.json # 茶具适配规则
│   │       └── weather_tea_map.json # 天气-茶饮推荐映射
│   ├── test_queries.json         # 检索评估测试集（50 条：S1×20 + S3×20 + S8×10）
│   ├── chroma_data/              # ChromaDB 向量索引持久化（自动生成，不入仓库）
│   └── checkpoints.db            # LangGraph 对话历史持久化（WAL 模式，不入仓库）
│
├── scripts/
│   ├── ingest_knowledge.py       # 知识库入库脚本：6 格式增量更新 + MD5 哈希检测
│   └── eval_retrieval.py         # 检索评估脚本：3 策略对比 + Recall/Precision/MRR
│
├── tests/                        # 单元测试（17 条，mock 所有外部依赖）
│   ├── __init__.py
│   ├── test_api.py               # FastAPI 端点测试（6 条）
│   ├── test_brewing.py           # S1 冲泡工具测试（3 条）
│   ├── test_knowledge.py         # S3 知识工具测试（2 条）
│   ├── test_weather.py           # S4 天气工具测试（3 条）
│   └── test_teahouse.py          # S5 茶馆工具测试（3 条）
│
└── docs/                         # 项目文档体系
    ├── PRD.md                    # 产品需求文档（7 场景设计 + 用户分层 + 验收标准）
    ├── ARCHITECTURE.md           # 技术架构设计（分层架构 + 数据流 + 部署方案）
    ├── API.md                    # API 接口文档（9 端点 + Swagger + 错误码）
    ├── KNOWLEDGE_BASE.md         # 知识库构建规范（格式要求 + 入库流程 + 检索策略）
    ├── EVALUATION_RESULTS.json    # 检索评估原始数据（3 策略 × 50 查询，机器可读）
    └── EVALUATION.md             # 检索效果测评报告（50 条测试集 + 全场景对比）
```

---

## 四、核心模块详细设计

### 4.1 utils 工具包

#### 4.1.1 config.py
```python
# 职责：从 .env 加载所有配置，提供统一入口
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # LLM
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "aliyun")
    DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY")
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")

    # Embedding
    EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "aliyun")
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-v4")

    # MCP API Keys
    AMAP_API_KEY = os.getenv("AMAP_API_KEY")
    TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

    # Paths
    CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./data/chroma_data")
    CHECKPOINTER_DB_PATH = os.getenv("CHECKPOINTER_DB_PATH", "./checkpoints.db")

    # Service
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", 9000))
```

#### 4.1.2 paths.py
```python
import os

# 项目根目录 (本文件位于 app/utils/，向上两级即为根)
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

def get_abs_path(relative_path: str) -> str:
    """返回相对于项目根目录的绝对路径"""
    return os.path.join(PROJECT_ROOT, relative_path)
```

#### 4.1.3 logger.py
```python
import logging
import sys

def get_logger(name: str, level=logging.INFO):
    logger = logging.getLogger(name)
    logger.setLevel(level)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(
        '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
    ))
    if not logger.handlers:
        logger.addHandler(handler)
    return logger
```

#### 4.1.4 prompt_loader.py
```python
from app.utils.paths import get_abs_path

def load_prompt(filename: str) -> str:
    """从 prompts 目录加载纯文本提示词"""
    path = get_abs_path(f"app/prompts/{filename}")
    with open(path, "r", encoding="utf-8") as f:
        return f.read().strip()

def load_system_prompt() -> str:
    return load_prompt("system_prompt.txt")

def load_rag_summary_prompt() -> str:
    return load_prompt("rag_summary.txt")

def load_report_prompt() -> str:
    return load_prompt("report_prompt.txt")
```

### 4.2 LLM 工厂模块

```python
# app/llm/factory.py
from langchain_community.chat_models.tongyi import ChatTongyi
from langchain_community.chat_models.ollama import ChatOllama
from app.utils.config import Config
from app.utils.logger import get_logger

logger = get_logger(__name__)

def get_llm(temperature=0.7):
    if Config.LLM_PROVIDER == "aliyun":
        logger.info("使用阿里云百炼 LLM")
        return ChatTongyi(
            model="qwen3.6-max-preview",
            dashscope_api_key=Config.DASHSCOPE_API_KEY,
            temperature=temperature
        )
    elif Config.LLM_PROVIDER == "ollama":
        logger.info(f"使用本地 Ollama LLM: {Config.OLLAMA_MODEL}")
        return ChatOllama(
            model=Config.OLLAMA_MODEL,
            base_url=Config.OLLAMA_BASE_URL,
            temperature=temperature
        )
    else:
        raise ValueError(f"不支持的 LLM_PROVIDER: {Config.LLM_PROVIDER}")

def get_embedding():
    from langchain_community.embeddings import DashScopeEmbeddings
    from langchain_community.embeddings import OllamaEmbeddings
    if Config.EMBEDDING_PROVIDER == "aliyun":
        return DashScopeEmbeddings(
            model=Config.EMBEDDING_MODEL,
            dashscope_api_key=Config.DASHSCOPE_API_KEY
        )
    elif Config.EMBEDDING_PROVIDER == "ollama":
        return OllamaEmbeddings(
            model=Config.OLLAMA_MODEL,
            base_url=Config.OLLAMA_BASE_URL
        )
    else:
        raise ValueError(f"不支持的 EMBEDDING_PROVIDER: {Config.EMBEDDING_PROVIDER}")
```

### 4.3 检索管线模块

#### 4.3.1 混合检索器
```python
# app/retrieval/hybrid_retriever.py
from langchain.retrievers import EnsembleRetriever
from langchain_community.retrievers import BM25Retriever
from chromadb import PersistentClient
from app.llm.factory import get_embedding
from app.utils.config import Config
from app.utils.logger import get_logger

logger = get_logger(__name__)

def build_hybrid_retriever(collection_name="tea_knowledge", top_k=10):
    # 1. Chroma 向量检索器
    client = PersistentClient(path=Config.CHROMA_PERSIST_DIR)
    from langchain_community.vectorstores import Chroma
    vectorstore = Chroma(
        client=client,
        collection_name=collection_name,
        embedding_function=get_embedding()
    )
    dense_retriever = vectorstore.as_retriever(search_kwargs={"k": top_k})

    # 2. BM25 关键词检索器
    # 从 Chroma 获取所有文档
    all_docs = vectorstore.get()["documents"]
    bm25_retriever = BM25Retriever.from_texts(all_docs)
    bm25_retriever.k = top_k

    # 3. 集成检索器 (RRF 融合)
    hybrid_retriever = EnsembleRetriever(
        retrievers=[dense_retriever, bm25_retriever],
        weights=[0.5, 0.5]  # 可配置权重
    )
    logger.info(f"混合检索器初始化完成, collection={collection_name}")
    return hybrid_retriever
```

#### 4.3.2 重排序
```python
# app/retrieval/reranker.py
from sentence_transformers import CrossEncoder
from app.utils.logger import get_logger

logger = get_logger(__name__)

class Reranker:
    def __init__(self, model_name="BAAI/bge-reranker-base"):
        self.model = CrossEncoder(model_name)
        logger.info(f"重排序模型加载完成: {model_name}")

    def rerank(self, query: str, docs: list[str], top_n=3) -> list[str]:
        pairs = [[query, doc] for doc in docs]
        scores = self.model.predict(pairs)
        # 按分数降序排列
        ranked = sorted(zip(docs, scores), key=lambda x: x[1], reverse=True)
        return [doc for doc, _ in ranked[:top_n]]
```

### 4.4 Agent 编排模块

#### 4.4.1 AgentState 定义
```python
# app/agent/state.py
from typing import TypedDict, Annotated, Optional
from langgraph.graph.message import add_messages

class AgentState(TypedDict):
    messages: Annotated[list, add_messages]      # 对话历史
    user_id: str                                  # 用户标识
    slots: dict                                   # 提取的槽位 {tea_name, tool_type, location, ...}
    current_scene: Optional[str]                  # 当前场景 S1-S8
    thought: Optional[str]                        # ReAct 当前思考
    observation: Optional[str]                    # ReAct 当前观察
```

#### 4.4.2 Checkpointer 初始化
```python
# app/memory/checkpointer.py
from langgraph.checkpoint.sqlite import SqliteSaver
from app.utils.config import Config
from app.utils.logger import get_logger

logger = get_logger(__name__)

def get_checkpointer():
    logger.info(f"初始化 SqliteSaver: {Config.CHECKPOINTER_DB_PATH}")
    return SqliteSaver.from_conn_string(Config.CHECKPOINTER_DB_PATH)
```

#### 4.4.3 ReAct 循环核心
```python
# app/agent/react_loop.py
from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from app.agent.state import AgentState
from app.llm.factory import get_llm
from app.tools import ALL_TOOLS
from app.utils.logger import get_logger

logger = get_logger(__name__)

llm = get_llm()
llm_with_tools = llm.bind_tools(ALL_TOOLS)

def agent_node(state: AgentState) -> AgentState:
    """ReAct 思考节点：LLM 决定下一步行动"""
    logger.info("Agent 进入思考阶段")
    response = llm_with_tools.invoke(state["messages"])
    return {
        "messages": [response],
        "thought": response.content if response.content else "选择工具调用"
    }

def tool_node(state: AgentState) -> AgentState:
    """ReAct 行动节点：执行工具调用"""
    last_message = state["messages"][-1]
    tool_calls = last_message.tool_calls
    if not tool_calls:
        return state
    logger.info(f"Agent 执行工具: {[tc['name'] for tc in tool_calls]}")
    # 执行工具并生成 ToolMessage
    messages = []
    for tc in tool_calls:
        tool = {t.name: t for t in ALL_TOOLS}[tc["name"]]
        result = tool.invoke(tc["args"])
        messages.append(ToolMessage(content=str(result), tool_call_id=tc["id"]))
    return {"messages": messages, "observation": str(messages)}

def should_continue(state: AgentState) -> str:
    """ReAct 决策：继续思考还是结束"""
    last_message = state["messages"][-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return END

def build_agent_graph():
    workflow = StateGraph(AgentState)
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", tool_node)
    workflow.set_entry_point("agent")
    workflow.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    workflow.add_edge("tools", "agent")
    return workflow.compile()
```

### 4.5 工具定义

#### 4.5.1 冲泡参数检索工具
```python
# app/tools/brewing.py
from langchain.tools import tool
from app.retrieval.hybrid_retriever import build_hybrid_retriever
from app.retrieval.reranker import Reranker

reranker = Reranker()

@tool
def get_brewing_params(tea_name: str, tool_type: str = "盖碗") -> str:
    """根据茶品名称和器具类型，获取定制冲泡参数（水温、茶水比、出汤时间等）。"""
    retriever = build_hybrid_retriever("tea_knowledge")
    query = f"{tea_name} {tool_type} 冲泡参数"
    docs = retriever.invoke(query)
    # 重排序取 top-3
    docs_text = [d.page_content for d in docs]
    top_docs = reranker.rerank(query, docs_text, top_n=3)
    return "\n\n".join(top_docs)
```

#### 4.5.2 知识问答工具
```python
# app/tools/knowledge.py
from langchain.tools import tool
import requests
from app.utils.config import Config

@tool
def search_tea_knowledge(query: str, use_web: bool = False) -> str:
    """搜索茶知识。优先检索本地知识库，若无结果或需联网则调用 Tavily。"""
    if not use_web:
        retriever = build_hybrid_retriever("tea_knowledge")
        docs = retriever.invoke(query)
        if docs:
            return "\n\n".join([d.page_content for d in docs[:3]])
    # 联网搜索
    if Config.TAVILY_API_KEY:
        resp = requests.post(
            "https://api.tavily.com/search",
            json={"api_key": Config.TAVILY_API_KEY, "query": query, "search_depth": "basic"}
        )
        results = resp.json().get("results", [])
        return "\n\n".join([r["content"] for r in results[:3]])
    return "未找到相关茶知识。"
```

#### 4.5.3 天气推荐工具
```python
# app/tools/weather.py
from langchain.tools import tool
import requests
from app.utils.config import Config

WEATHER_TEA_MAP = {
    "晴": ["绿茶", "新白茶", "轻发酵乌龙"],
    "多云": ["乌龙茶", "黄茶"],
    "阴": ["茉莉花茶", "高香乌龙"],
    "雨": ["熟普", "红茶", "老白茶"],
    "雪": ["熟普", "老茶头"]
}

@tool
def get_weather_recommendation(city: str = "北京") -> str:
    """获取城市天气并推荐今日适合的茶类。"""
    if not Config.WEATHER_API_KEY:
        return "天气服务未配置。"
    # 使用高德天气 API
    # 使用高德天气 API
#### 4.5.4 附近茶馆工具
```python
# app/tools/teahouse.py
from langchain.tools import tool
import requests
from app.utils.config import Config

@tool
def search_nearby_teahouses(location: str) -> str:
    """搜索附近茶馆或茶叶店。"""
    if not Config.AMAP_API_KEY:
        return "高德地图服务未配置。"
    # 高德 POI 搜索 API
    resp = requests.get("https://restapi.amap.com/v3/place/text", params={
        "key": Config.AMAP_API_KEY,
        "keywords": "茶馆|茶叶店",
        "location": location,
        "radius": 5000,
        "sortrule": "distance"
    })
    pois = resp.json().get("pois", [])[:5]
    return "\n".join([f"{p['name']} | {p['address']} | 距离: {p['distance']}m" for p in pois])
```

#### 4.5.5 每日一茶工具
```python
# app/tools/daily_tea.py
from langchain.tools import tool
import random
import json
from app.utils.paths import get_abs_path

with open(get_abs_path("data/daily_tea.json"), "r", encoding="utf-8") as f:
    DAILY_TEA_LIST = json.load(f)

@tool
def daily_tea_recommendation() -> str:
    """随机推荐一款茶，附带冲泡指南和趣味知识。"""
    tea = random.choice(DAILY_TEA_LIST)
    return f"今日推荐：{tea['name']}\n产区：{tea['origin']}\n特点：{tea['feature']}\n冲泡建议：{tea['brewing']}\n趣味知识：{tea['trivia']}"
```

#### 4.5.6 品鉴引导工具
```python
# app/tools/tasting.py
from langchain.tools import tool
from app.llm.factory import get_llm
from app.utils.prompt_loader import load_report_prompt

@tool
def tasting_guide(user_description: str, tea_name: str, brewing_params: str = "") -> str:
    """基于用户描述生成结构化的品鉴笔记。"""
    llm = get_llm(temperature=0.5)
    prompt = load_report_prompt().format(
        tea_name=tea_name,
        brewing_params=brewing_params,
        user_description=user_description
    )
    return llm.invoke(prompt).content
```

#### 4.5.7 工具注册汇总
```python
# app/tools/__init__.py
from app.tools.brewing import get_brewing_params
from app.tools.knowledge import search_tea_knowledge
from app.tools.weather import get_weather_recommendation
from app.tools.teahouse import search_nearby_teahouses
from app.tools.daily_tea import daily_tea_recommendation
from app.tools.tasting import tasting_guide

ALL_TOOLS = [
    get_brewing_params,
    search_tea_knowledge,
    get_weather_recommendation,
    search_nearby_teahouses,
    daily_tea_recommendation,
    tasting_guide,
]
```

### 4.6 FastAPI 接口层

```python
# app/main.py
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from app.agent.react_loop import build_agent_graph
from app.memory.checkpointer import get_checkpointer
from app.utils.config import Config
from app.utils.logger import get_logger

logger = get_logger(__name__)
app = FastAPI(title="茶语·Agent + RAG")

# 初始化 Agent Graph
agent_graph = build_agent_graph()
checkpointer = get_checkpointer()

class ChatRequest(BaseModel):
    user_id: str
    message: str
    session_id: str = "default"

class ChatResponse(BaseModel):
    response: str
    scene: str = ""
    suggestions: list = []

@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    logger.info(f"收到用户 {req.user_id} 消息: {req.message[:50]}...")
    config = {"configurable": {"thread_id": f"{req.user_id}_{req.session_id}"}}
    inputs = {
        "messages": [("user", req.message)],
        "user_id": req.user_id,
        "slots": {},
        "current_scene": None
    }
    result = agent_graph.invoke(inputs, config)
    last_msg = result["messages"][-1]
    return ChatResponse(response=last_msg.content, scene=result.get("current_scene", ""))

@app.get("/health")
async def health():
    return {"status": "ok"}

# 托管静态前端文件
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
```

---

## 五、数据流

### 5.1 完整请求流程（以 S1 冲泡引导为例）
```
1. 用户发送 "蜜兰香盖碗怎么泡" → POST /chat
2. FastAPI 接收，构造 AgentState，注入 Checkpointer 配置
3. Agent Graph 启动，进入 agent_node（思考）
4. LLM 分析用户意图，识别场景=S1，提取槽位 tea_name=蜜兰香, tool_type=盖碗
5. LLM 决定调用工具 get_brewing_params(tea_name="蜜兰香", tool_type="盖碗")
6. 进入 tool_node，执行 get_brewing_params
   - 构造 query="蜜兰香 盖碗 冲泡参数"
   - 混合检索器并行调用 Chroma + BM25，RRF 融合取 top-5
   - Reranker 重排取 top-3
   - 返回文本片段
7. tool_node 将结果包装为 ToolMessage，追加到 messages
8. 回到 agent_node，LLM 基于观察结果生成最终回答
9. 输出给用户
```

### 5.2 多轮对话状态持久化
- 每轮对话的 AgentState 通过 SqliteSaver 自动存储到 `checkpoints.db`。
- 下次同一 `user_id` + `session_id` 发起对话时，自动恢复历史消息和槽位。
- 用户偏好和品鉴笔记存入 ChromaDB，支持跨会话检索。

---

## 六、知识库构建规范（简要）

### 6.1 数据入库流程
```bash
# 将所有 data/processed 下的文档向量化并存入 ChromaDB
python scripts/ingest_knowledge.py
```

脚本逻辑：
1. 遍历 `data/processed/` 下所有 Markdown 文件。
2. 使用 `RecursiveCharacterTextSplitter(chunk_size=500, overlap=100)` 分块。
3. 调用阿里云百炼 Embedding 向量化。
4. 存入 ChromaDB 的 `tea_knowledge` Collection。

### 6.2 文档格式要求
- 冲泡参数必须结构化，每条包含：茶名、器具类型、水温、茶水比、出汤时间、贴士。
- 风味描述和茶知识可为自然段落。

---

## 七、部署方案

### 7.1 本地开发
```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置 .env (从 .env.example 复制并填写)

# 3. 初始化知识库
python scripts/ingest_knowledge.py

# 4. 启动 FastAPI
uvicorn main:app --host 0.0.0.0 --port 9000 --reload
```

### 7.2 阿里云 ECS 部署
```bash
# 1. SSH 登录 ECS
ssh root@<公网IP>

# 2. 安装 Python 3.10+
apt update && apt install python3.10 python3-pip -y

# 3. 拉取代码
git clone <your-repo> /opt/tea-rag
cd /opt/tea-rag

# 4. 安装依赖
pip install -r requirements.txt

# 5. 配置 .env (手动编辑)

# 6. 初始化知识库
python scripts/ingest_knowledge.py

# 7. 后台启动
nohup uvicorn app.main:app --host 0.0.0.0 --port 80 &

# 8. 阿里云安全组开放 80 端口，浏览器访问 http://<公网IP>
```

---

## 八、附录

### 8.1 架构决策记录
- ADR-001：选择阿里云百炼作为主 LLM，Ollama 作为备用，通过工厂模式切换。
- ADR-002：选择 ChromaDB 统一存储知识、用户偏好、笔记，避免多数据库运维。
- ADR-003：检索管线采用稠密+BM25+RRF+重排序四阶段。
- ADR-004：记忆采用 LangGraph SqliteSaver 持久化，支持跨会话上下文恢复。
- ADR-005：不引入 Docker/Nginx，采用 uvicorn 裸启 FastAPI，直接托管静态文件，降低部署复杂度。

### 8.2 待扩展项
- hou-tea MCP Server 接入（增强 S6 每日一茶数据来源）。
- P3 存茶功能（已有知识储备，未来可通过少量代码实现）。
- 多模态识别（干茶/茶汤图片辅助推荐）。