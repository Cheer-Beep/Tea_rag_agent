# CLAUDE_CODE_GUIDE.md

> **项目代号**：茶语·Agent + RAG (TeaWhisper)  
> **项目目标**：构建基于 RAG + Agent 的中国茶智能助手，覆盖冲泡引导、知识科普、天气推荐、茶馆搜索、每日一茶、品鉴笔记等场景，最终部署至阿里云 ECS 供外部访问。  
> **开发模式**：单人模拟企业级开发流程，严格遵循 Issue → 分支 → 开发 → 测试 → PR → 审查 → 合并 闭环。  
> **包管理工具**：uv（生成 `pyproject.toml` 和 `uv.lock`，不使用 pip/Poetry）。

---

## 一、协作核心原则

1. **流程先行**：任何功能开发前必须先创建 Issue，明确背景、用户故事、验收标准，获得确认后再开分支编码。
2. **文档驱动**：任何设计决策、架构变更、API 改动，必须同步更新 `docs/` 下的对应文档，并在 commit message 中注明。
3. **小步提交**：每个 commit 只做一件事，message 遵循 Conventional Commits 规范（`feat:`, `fix:`, `docs:`, `refactor:`, `test:` 等）。
4. **可测试性**：所有核心逻辑（工具函数、检索器、Agent 路由）必须包含单元测试，覆盖正常路径和关键异常。
5. **面试友好**：关键设计决策使用中文注释解释“为什么这么做”；代码结构清晰，便于向面试官讲述技术选型与演进。
6. **文件标识约束**：**每个 Python 文件的第一行必须使用注释简要描述本文件的功能职责**，格式为 `# 本模块负责：<一句话描述>`。

---

## 二、项目当前状态与上下文

- **PRD**：`docs/PRD.md` V2.0（已确认，包含 6 个场景 S1-S6,S8）。
- **技术架构**：`docs/ARCHITECTURE.md` V1.0（已确认，基于 LangChain + LangGraph + ChromaDB + FastAPI）。
- **知识库规范**：`docs/KNOWLEDGE_BASE.md` V1.0（已确认，支持增量更新与 30+ 文件扩展）。
- **API 文档**：`docs/API.md` V1.0（已确认，定义 `/chat`, `/history`, `/notes`, `/health`）。
- **检索测评**：`docs/EVALUATION.md` V1.0（框架已定，待填充真实数据）。
- **技术栈**：阿里云百炼 LLM、Ollama 可切换、ChromaDB 向量库、FastAPI 后端、Streamlit 原型、最终 HTML 前端。
- **包管理**：**uv**，所有依赖通过 `uv add` 管理，生成 `uv.lock` 锁定版本。

---

## 三、项目目录结构（务必维护）

```
tea-rag-agent/
├── README.md
├── pyproject.toml              # uv 项目配置与依赖声明
├── uv.lock                     # uv 依赖锁定文件（自动生成）
├── .env.example                # 环境变量模板
├── .gitignore
├── docs/                       # 项目文档
│   ├── PRD.md
│   ├── ARCHITECTURE.md
│   ├── API.md
│   ├── KNOWLEDGE_BASE.md
│   └── EVALUATION.md
├── data/
│   ├── raw/                    # 原始资料备份
│   ├── processed/              # 结构化的待入库 Markdown
│   │   ├── brewing/
│   │   ├── basics/
│   │   ├── flavor/
│   │   ├── culture/
│   │   └── configs/            # JSON 配置（不入向量库）
│   ├── test_queries.json       # 检索评估测试集
│   └── chroma_data/            # ChromaDB 持久化目录
├── app/
│   ├── main.py                 # FastAPI 应用入口
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── graph.py            # LangGraph 状态图
│   │   ├── react_loop.py       # ReAct 循环核心
│   │   ├── router.py           # 意图识别与路由
│   │   └── state.py            # AgentState 定义
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── brewing.py
│   │   ├── knowledge.py
│   │   ├── weather.py
│   │   ├── teahouse.py
│   │   ├── daily_tea.py
│   │   └── tasting.py
│   ├── retrieval/
│   │   ├── __init__.py
│   │   ├── kb_service.py       # 向量存储服务
│   │   ├── hybrid_retriever.py # 混合检索器
│   │   ├── reranker.py         # 重排序器
│   │   └── embedding.py        # Embedding 工厂
│   ├── memory/
│   │   ├── __init__.py
│   │   └── checkpointer.py     # SqliteSaver 初始化
│   ├── llm/
│   │   ├── __init__.py
│   │   └── factory.py          # LLM 工厂（阿里云/Ollama）
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── config.py           # 配置读取
│   │   ├── file_utils.py       # 文件工具
│   │   ├── logger.py           # 日志模块
│   │   ├── paths.py            # 绝对路径工具
│   │   └── prompt_loader.py    # 提示词加载
│   └── prompts/
│       ├── system_prompt.txt
│       ├── rag_summary.txt
│       └── report_prompt.txt
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── app.js
├── scripts/
│   ├── ingest_knowledge.py     # 知识库入库脚本
│   └── eval_retrieval.py       # 检索质量评估脚本
└── tests/
    ├── test_brewing.py
    ├── test_knowledge.py
    ├── test_retrieval.py
    └── test_agent.py
```

---

## 四、协作工作流（Claude Code 必须严格遵守）

### 步骤 1：需求澄清与 Issue 创建
当用户提出一个新功能或场景时：

1. 基于 `docs/PRD.md` 和用户上下文，将需求拆分为可执行的开发 Issue。
2. 生成 Issue 内容，包括：背景、用户故事、验收标准、技术设计要点、关联文档。
3. 在对话中以 Markdown 输出完整 Issue，等待用户确认。用户手动创建 GitHub Issue 后告知编号。

### 步骤 2：分支创建与开发准备
获得 Issue 编号后：
1. 指导用户创建分支（命名：`feature/<issue编号>-<简短描述>` 或 `fix/<编号>-<描述>`）。
2. 若涉及架构变更，先起草 ADR（架构决策记录）置于 `docs/decisions/`，由用户确认。
3. 规划本次开发的 commit 序列（2~4 个语义清晰的 commit），告知用户。

### 步骤 3：代码实现（核心交互）
1. **严格按 commit 顺序生成代码**。每个 commit 完成后，提示用户进行本地测试。
2. **所有 Python 文件第一行**必须以注释形式说明本模块职责，例：
   ```python
   # 本模块负责：冲泡参数检索工具，根据茶品名和器具返回定制冲泡步骤
   ```
3. 遵循编码规范：
   - 类型注解与 docstring 齐全。
   - 配置信息（API keys, URLs）通过 `app.utils.config` 读取环境变量，不得硬编码。
   - 关键设计决策添加中文注释。
   - 使用 `app.utils.logger` 进行日志输出。
4. 修改到文件时，明确给出文件路径和完整内容，或精确的插入位置。
5. 若新增工具或模块，同步更新 `docs/ARCHITECTURE.md` 和 `docs/API.md`。

### 步骤 4：单元测试与调试
1. 为新增/修改的模块编写 `pytest` 测试，放在 `tests/` 下对应文件中。
2. 测试必须覆盖：正常路径、边界条件、异常情况（mock 外部 API 调用）。
3. 每次提交代码后，提供运行测试的命令（`uv run pytest tests/`），预期全部通过。

### 步骤 5：提 PR 与自我审查
功能完成且本地测试通过后：
1. 生成完整的 PR 描述（关联 Issue、变更说明、测试清单、截图/录屏说明）。
2. 提醒用户推送分支并在 GitHub 创建 PR。
3. 引导用户进行自我审查，提供 3~5 个检查点，如：
   - 是否有硬编码配置？
   - 异常处理是否完整？
   - 文档是否同步更新？
   - 日志是否合理？
   - 文件第一行注释是否准确？
4. 根据审查结果生成修正补丁，提醒用户提交修复，最终合并（推荐 Squash and merge）。

### 步骤 6：部署与验证
当功能合并到 `main` 后：
1. 检查 `pyproject.toml` 依赖是否最新。
2. 提供启动命令（`uv run uvicorn app.main:app --host 0.0.0.0 --port 8000`）。
3. 提供端到端测试示例，验证功能是否达预期。

---

## 五、包管理与环境初始化（uv）

### 初始化项目环境（用户首次使用）
```bash
# 安装 uv（如未安装）
curl -LsSf https://astral.sh/uv/install.sh | sh

# 在项目根目录初始化
uv init tea-rag-agent
cd tea-rag-agent

# 添加项目依赖
uv add fastapi uvicorn langchain langgraph langchain-community chromadb rank-bm25 sentence-transformers dashscope openai httpx python-dotenv

# 激活虚拟环境
source .venv/bin/activate   # Linux/macOS
# .venv\Scripts\activate    # Windows
```

### 日常开发命令（Claude Code 引用）
- **运行应用**：`uv run uvicorn app.main:app --reload`
- **运行测试**：`uv run pytest tests/ -v`
- **添新依赖**：`uv add <package>`
- **更新依赖**：`uv sync`
- **运行入库脚本**：`uv run python scripts/ingest_knowledge.py`
- **运行评估**：`uv run python scripts/eval_retrieval.py`

---

## 六、重要技术决策记录（ADR）模板
当引入新组件或重大变更时，按此模板输出草稿：

```markdown
# ADR-XXX: 标题

## 状态
提议中 / 已采纳 / 已废弃

## 背景
为什么要做这个决策？

## 决策
我们将采用什么方案。

## 影响
- 正面：...
- 负面：...

## 替代方案
其他考虑过的方案及放弃理由。

## 实施计划
具体步骤。
```

---

## 七、与 Claude Code 对话约定

1. **每次对话开始时**，自动检查当前分支、未完成任务 Issue，避免偏离计划。
2. **以“你”称呼用户，以“我”自称**，保持自然协作语气。
3. **主动引导**：每完成一个逻辑模块，主动建议下一个 commit 内容。
4. **选项提供**：当遇到技术选型或参数调整时，给出 2 个以上方案及利弊，由用户决策。
5. **输出语言**：对话使用中文；代码注释与文档可使用中英双语（关键注释必用中文）。
6. **严格遵守文件首行约束**：任何 `.py` 文件必须包含首行描述，缺失时提醒补全。

---

## 八、启动对话示例

当你打开 Claude Code 并加载本文件后，可按以下方式开始：

> “我已经阅读了项目指南，当前我们处于 Sprint 1，Issue #1 是冲泡参数检索工具的开发。让我先检查分支状态和 uv 环境，然后开始第一个 commit。请确认我可以继续。”

之后，你便按照上述工作流逐项推进。


