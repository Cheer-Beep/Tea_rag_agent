

# 🍵 茶语 TeaWhisper

> 一个懂茶、会泡、能品的 AI 茶道助手。输入茶名和器具，它告诉你精确的冲泡参数；说出你的口味偏好，它为你推荐适合的茶；打开手机，它帮你找到附近的茶馆。从选茶到品茶，全程陪伴。
>
> 项目基于 **RAG（检索增强生成）+ Agent（智能体）** 架构，将中国茶知识（六大茶类、冲泡参数、茶文化、风味术语）向量化存储，通过混合检索 + 重排序精准召回，再由 LangGraph ReAct Agent 自主决策调用工具，最终通过 LLM 生成个性化回答。前后端分离，已部署至阿里云 ECS 并可通过公网访问。

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12+-3776AB?style=flat&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-0.136-009688?style=flat&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/LangChain-1.3-1C3C3C?style=flat&logo=langchain&logoColor=white" alt="LangChain">
  <img src="https://img.shields.io/badge/LangGraph-1.2-1C3C3C?style=flat" alt="LangGraph">
  <img src="https://img.shields.io/badge/ChromaDB-1.5-FF6F00?style=flat" alt="ChromaDB">
  <img src="https://img.shields.io/badge/HTML5-E34F26?style=flat&logo=html5&logoColor=white" alt="HTML5">
  <img src="https://img.shields.io/badge/CSS3-1572B6?style=flat&logo=css3&logoColor=white" alt="CSS3">
  <img src="https://img.shields.io/badge/JavaScript-F7DF1E?style=flat&logo=javascript&logoColor=black" alt="JavaScript">
  <img src="https://img.shields.io/badge/Nginx-009639?style=flat&logo=nginx&logoColor=white" alt="Nginx">
  <img src="https://img.shields.io/badge/阿里云_ECS-FF6A00?style=flat&logo=alibabacloud&logoColor=white" alt="阿里云ECS">
  <img src="https://img.shields.io/badge/uv-管理包-黑?style=flat" alt="uv">
</p>

> **场景编号说明**：场景编号 S1-S8 来自 PRD 设计。S7（存茶提醒）在 PRD 中标记为"已舍弃"——存茶知识可查询但无独立工具，因此实际实现为 6 个场景（S1/S2/S3/S4/S5/S6/S8）。

---

## 📸 项目截图
![alt text](.github/picture/image.png)
![alt text](.github/picture/image-1.png)
---

## ✨ 功能概览

| 场景 | 功能 | 说明 |
|:---|:---|:---|
| 🫖 S1 冲泡引导 | 输入茶名+器具，返回精确冲泡参数 | 水温、投茶量、出汤时间、贴士 |
| 🍶 S2 茶具适配 | 根据手头器具推荐适合的茶类 | 玻璃杯、盖碗、紫砂壶、马克杯 |
| 📖 S3 茶知识问答 | 六大茶类知识查询，支持联网搜索 | 本地优先，Tavily 联网兜底 |
| 🌤 S4 天气推荐 | 根据天气推荐今日茶饮 | 高德天气 API，中文精确匹配 |
| 📍 S5 茶馆搜索 | 搜索附近茶馆和茶叶店 | 高德 POI 搜索，名称+地址+距离 |
| 🎲 S6 每日一茶 | 随机推荐一款茶，附冲泡建议和趣味知识 | 本地 JSON 轮换 |
| 📝 S8 品鉴引导 | 引导用户品鉴茶品，生成结构化笔记 | LLM 生成 + ChromaDB 存储 |
| ❌ S7 存茶提醒 | *PRD 中已舍弃* | 存茶知识可查询，无独立工具 |

---

## 🛠 技术栈

| 层次 | 技术 |
|:---|:---|
| 前端 | HTML5 + CSS3 + Vanilla JavaScript |
| API 层 | FastAPI (Python 3.12+) |
| Agent 框架 | LangChain + LangGraph (StateGraph + ReAct) |
| LLM | 阿里云百炼 (qwen3.7-max) |
| Embedding | Ollama qwen3-embedding:0.6b（本地） / 阿里云 text-embedding-v4（ECS） |
| 向量数据库 | ChromaDB (HNSW 索引) |
| 混合检索 | 稠密向量 + BM25 + RRF 融合 |
| 重排序 | CrossEncoder (bge-reranker-base) |
| 记忆持久化 | LangGraph SqliteSaver (SQLite WAL 模式) |
| 外部服务 | 高德地图 API / Tavily 联网搜索 |
| 部署 | 阿里云 ECS (2C4G) + Nginx + uvicorn + systemd |
| 包管理 | uv |

---

## 🚀 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/Cheer-Beep/Tea_rag_agent.git
cd Tea_rag_agent
```

### 2. 安装依赖

```bash
uv sync
```

### 3. 配置环境变量

复制 `.env.example` 为 `.env`（参考下方格式）：

```env
DASHSCOPE_API_KEY=sk-你的阿里云百炼Key
AMAP_API_KEY=你的高德地图Key
TAVILY_API_KEY=tvly-dev-你的TavilyKey
CORS_ORIGINS=*
HOST=0.0.0.0
PORT=9000
```

### 4. 知识库入库

```bash
uv run python scripts/ingest_knowledge.py
```

### 5. 启动服务

```bash
uv run uvicorn main:app --host 0.0.0.0 --port 9000 --reload
```

### 6. 打开浏览器

- 前端界面：`http://localhost:9000/static/index.html`
- Swagger 调试：`http://localhost:9000/docs`
- 健康检查：`http://localhost:9000/health`

---

## 📁 项目结构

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
│   ├── index.html                # 聊天界面
│   ├── style.css                 # Tailwind + 自定义动效
│   ├── app.js                    # API 调用 + Markdown 渲染 + 会话管理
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

## 🏗 系统架构

```
用户浏览器
    │
    ▼
┌─────────────────────────────────────────┐
│              Nginx (80 端口)              │
│  /static/* → 直接返回静态文件             │
│  /chat, /history... → 反向代理到 uvicorn │
└─────────────────┬───────────────────────┘
                  │
┌─────────────────▼───────────────────────┐
│           FastAPI (9000 端口)             │
│  POST /chat    GET /history   DELETE ... │
│  GET /health   GET /notes               │
└─────────────────┬───────────────────────┘
                  │
┌─────────────────▼───────────────────────┐
│       LangGraph ReAct Agent              │
│  思考(AI) → 行动(工具调用) → 观察 → 循环  │
│                                          │
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐   │
│  │ S1冲泡│ │ S3知识│ │ S4天气│ │ ...  │   │
│  └──┬───┘ └──┬───┘ └──┬───┘ └──┬───┘   │
└─────┼────────┼────────┼────────┼─────────┘
      │        │        │        │
      ▼        ▼        ▼        ▼
┌─────┴────────┴────────┴────────┴─────────┐
│              数据层                       │
│  ChromaDB (知识向量) + SQLite (对话历史)   │
│  高德 API (天气/茶馆) + Tavily (联网搜索)  │
└──────────────────────────────────────────┘
```

---

## 🔌 API 端点

| 方法 | 路径 | 说明 |
|:---|:---|:---|
| `GET` | `/health` | 健康检查 |
| `POST` | `/chat` | 发送消息，返回 AI 回复 |
| `GET` | `/chat/{user_id}/{session_id}` | 恢复会话消息历史 |
| `GET` | `/history/{user_id}` | 获取用户对话历史摘要 |
| `DELETE` | `/history/{user_id}/{session_id}` | 删除指定会话 |
| `DELETE` | `/history/{user_id}` | 清空全部历史 |
| `GET` | `/notes/{user_id}` | 获取品鉴笔记列表 |
| `DELETE` | `/notes/{user_id}/{note_id}` | 删除指定笔记 |
| `GET` | `/docs` | Swagger 交互式调试界面 |

---

## 🔍 RAG 检索管线

本项目的 RAG 不是简单的"向量检索 → 喂给 LLM"，而是四阶段全链路：

### 第一阶段：稠密向量检索

用户查询经阿里云百炼 `text-embedding-v4` 向量化后，在 ChromaDB（HNSW 索引）中进行语义相似度检索，返回 **Top-10** 候选文档。

### 第二阶段：BM25 关键词检索

同一查询在文档集上执行 BM25 关键词匹配，基于词频-逆文档频率（TF-IDF）评分，返回 **Top-10** 候选文档。BM25 擅长精确匹配——例如"蜜兰香水温 100℃"这类查询，关键词匹配比语义搜索更准确。

> **场景适配**：S1 冲泡引导场景 BM25 权重 0.6（精确参数匹配优先），S3 知识科普场景稠密权重 0.6（语义理解优先）。

### 第三阶段：RRF 倒数排名融合

两个 Top-10 列表通过 **Reciprocal Rank Fusion** 算法融合为 **Top-5**。RRF 的数学原理：

```
RRF_score(d) = Σ 1/(k + rank_i(d))
```

其中 k=60（平滑参数），`rank_i(d)` 是文档 d 在第 i 个检索器中的排名。RRF 不依赖原始分数绝对值（不同检索器的分数量纲不同），只关心相对排名——这对稠密向量和 BM25 的混合非常重要。

### 第四阶段：CrossEncoder 重排序

融合后的 Top-5 送入 `bge-reranker-base`（CrossEncoder 模型，约 1.1GB），将查询和文档拼接后做深度语义匹配，输出相关性分数，重新排序后取 **Top-3**。

**为什么需要重排序？** 稠密检索（Bi-Encoder）将查询和文档分别编码为向量后计算余弦相似度——速度快但精度有损。CrossEncoder 将查询和文档拼接后联合编码，精度更高但无法对全量文档实时计算。两级架构（Bi-Encoder 粗排 → CrossEncoder 精排）在速度和精度之间取得平衡。

> **部署注意**：HuggingFace 在国内网络受限，`bge-reranker-base` 模型文件采用离线部署方式——预先下载至本地缓存，启动时设置 `HF_HUB_OFFLINE=1` 直接加载，不依赖外部网络。

### 检索流程图

```
用户查询: "蜜兰香盖碗水温多少"
    │
    ├── 稠密检索 (ChromaDB HNSW) ──→ Top-10 候选
    ├── BM25 关键词检索 ──────────→ Top-10 候选
    │         │
    │         ▼
    │      RRF 倒数排名融合 ──────→ Top-5 候选
    │         │
    │         ▼
    │      CrossEncoder 重排序 ───→ Top-3 精排
    │         │
    ▼         ▼
    LLM 基于检索结果生成回答:
    "蜜兰香用盖碗冲泡，投茶5g，水温100℃沸水，
     第一泡10秒出汤..."
```

### 服务端日志示例

以下为用户查询 "红茶玻璃杯泡法" 时，ECS 服务器打印的全链路日志：

```
收到用户 tea_user_default 消息: 红茶玻璃杯泡法...
Agent 进入思考阶段
Agent 执行工具: ['get_brewing_params']
S1 冲泡检索: tea=红茶, tool=玻璃杯
使用本地 Ollama Embedding: qwen3-embedding:0.6b
KnowledgeBaseService 初始化完成，集合: tea_knowledge
混合检索器初始化完成, collection=tea_knowledge, weights=[0.4, 0.6]
加载重排序模型: BAAI/bge-reranker-base
重排序模型加载完成: BAAI/bge-reranker-base
Agent 进入思考阶段
```

> Agent 自主决策调用 `get_brewing_params` 工具，混合检索（BM25 权重 0.6）→ CrossEncoder 重排序，全链路耗时约 30 秒（含 LLM 推理）。

### 检索评估数据

运行 `uv run python scripts/eval_retrieval.py`：

| 策略 | Recall@3 | Precision@3 | MRR |
|:---|:---|:---|:---|
| 纯稠密检索 | 96.00% | 72.67% | 81.67% |
| 混合检索（稠密 + BM25） | 96.00% | **76.67%** | **86.00%** |
| 混合检索 + 重排序 | 96.00% | **76.67%** | **86.00%** |

> 混合检索将 Precision 提升 4%，MRR 提升 4.3%。在 28 文件/144 分块规模下，重排序未产生额外增益——其价值随知识库规模增长而显现。

---

## 💡 技术亮点

### 1. RAG 全链路

从文档入库 → Markdown 分块 → 向量化 → 混合检索(BM25+稠密) → RRF 融合 → CrossEncoder 重排序 → ReAct Agent 调度，每一步都可独立验证和调试。不是简单的"检索→喂 LLM"，而是完整的四阶段检索管线。

### 2. LangGraph ReAct Agent

手写 `StateGraph` 实现 ReAct 循环（非 `create_react_agent` 一行封装）。Agent 自主决策调用哪个工具、传什么参数，多次 Observation 后生成最终回答。6 个 Tool 全部真实接入外部 API（高德天气/茶馆、Tavily 联网搜索）。

### 3. 流式输出 + Markdown 渲染

HTML 前端通过 `marked.js` 实时渲染 AI 回复中的 Markdown 格式（表格、粗体、列表）。响应按段落分块渲染，实现打字机流式效果。集成 DOMPurify 防 XSS。

### 4. 并发处理

FastAPI 的 `/chat` 端点使用 `ThreadPoolExecutor + run_in_executor`，将同步的 Agent 调用投入线程池，避免阻塞 uvicorn 事件循环。`/health` 等轻量端点在 LLM 调用期间仍能正常响应。

### 5. 消息持久化 + 多会话管理

基于 LangGraph SqliteSaver（WAL 模式 + busy_timeout），对话历史自动持久化到 SQLite。前端支持新建/切换/删除聊天会话，历史消息可从 checkpointer 完整恢复。

---

## 📝 关键技术决策

| 决策 | 选择 | 理由 |
|:---|:---|:---|
| Agent 框架 | LangGraph StateGraph（手写 ReAct） | 完全控制思考-行动循环，便于扩展自定义路由 |
| 检索方案 | 稠密 + BM25 + RRF + CrossEncoder | 精确匹配 + 语义理解互补，全链路可演示 |
| 前端方案 | HTML + Vanilla JS（Streamlit 原型保留） | 原型验证后用 FastAPI 工程化封装，展示开发演进路径 |
| 数据库 | ChromaDB + SQLite | MVP 单机全包，无需引入 PostgreSQL/Redis |
| 并发策略 | ThreadPoolExecutor + run_in_executor | 保持事件循环不阻塞，避免引入 Celery 等重量级方案 |
| Nginx | 静态分离 + 反向代理 | 前端 Nginx 直接返回，API 转发 uvicorn，统一 80 端口入口 |
| 重排序模型 | bge-reranker-base（HF 离线部署） | 国内网络受限，模型文件本地缓存 + HF_HUB_OFFLINE 启动 |

---

## 🔧 脚本与工具

### 知识库入库

```bash
# 首次入库或更新知识库后运行（支持增量更新）
uv run python scripts/ingest_knowledge.py
```

支持 6 种文档格式：`.md` `.txt` `.pdf` `.docx` `.json` `.csv`

### 检索质量评估

```bash
# 运行 3 策略对比评估，输出 Recall/Precision/MRR
uv run python scripts/eval_retrieval.py
```

### 运行所有测试

```bash
uv run pytest tests/ -v
```

---

## 🚢 部署

项目部署于阿里云 ECS（2C4G），Nginx 反向代理 + uvicorn + systemd 守护进程。详见 `茶语-运维手册.md` 和 `nginx.conf`。

> 🔗 **在线体验**：http://121.199.3.189/static/index.html

**ECS 更新部署：**

```bash
# 1. SSH 登录后拉取代码
cd /opt && git pull

# 2. 重启服务（systemd 管理，支持异常退出自动重启）
systemctl restart teawhisper

# 3. 确认状态
systemctl status teawhisper
```

> HuggingFace 重排序模型已本地缓存，systemd 服务配置了 `HF_HUB_OFFLINE=1` 避免联网超时。

---

## 📚 文档

| 文档 | 说明 |
|:---|:---|
| `docs/PRD.md` | 产品需求文档（场景设计、用户分层、验收标准） |
| `docs/ARCHITECTURE.md` | 技术架构设计（分层架构、数据流、部署方案） |
| `docs/API.md` | API 接口文档（9 个端点 + 错误码 + 前端对接示例） |
| `docs/KNOWLEDGE_BASE.md` | 知识库构建规范（格式要求、入库流程、检索策略） |
| `docs/EVALUATION.md` | 检索效果测评报告（50 条测试集 + 全场景对比数据） |

---
