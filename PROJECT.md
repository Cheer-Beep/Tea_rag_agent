# PROJECT.md

# 项目说明文档

## 项目定位
一个基于 RAG + Agent 的中国茶智能助手，覆盖选茶、存茶、泡茶、品茶、茶知识科普全链条，
为用户提供个性化的冲泡指导、品鉴教学、天气推荐、茶馆搜索等服务。

## 技术栈
- LLM: 阿里云百炼 (主) / Ollama (备)
- Embedding: 阿里云百炼 text-embedding-v2
- 向量库: ChromaDB
- 检索管线: 稠密向量 + BM25 + RRF 融合 + CrossEncoder 重排序
- Agent: LangChain + LangGraph (ReAct 模式)
- 记忆: LangGraph SqliteSaver (持久化)
- API: FastAPI
- 前端: Streamlit (原型) → HTML (最终)
- 部署: 阿里云 ECS + uvicorn
- 包管理: uv
- MCP 工具: 天气、高德地图、Tavily、hou-tea

## 目录结构
```
tea-rag-agent/
├── app/               # 应用主代码
│   ├── main.py        # FastAPI 入口
│   ├── agent/         # Agent 编排 (ReAct, 路由, 状态)
│   ├── tools/         # 6 个业务工具
│   ├── retrieval/     # 检索管线 (混合检索, 重排, 向量服务)
│   ├── llm/           # LLM 工厂
│   ├── memory/        # 记忆持久化
│   ├── utils/         # 工具包 (配置, 日志, 路径, 提示词加载)
│   └── prompts/       # 提示词模板
├── frontend/          # 前端 HTML/CSS/JS
├── data/              # 知识文档与向量库
├── docs/              # 项目文档
├── scripts/           # 入库与评估脚本
├── tests/             # 测试用例
├── pyproject.toml     # uv 项目定义
└── uv.lock            # 依赖锁定文件
```

## 核心业务流程
详见 @docs/PRD.md 中的 6 个场景 (S1 冲泡引导、S2 茶具适配、S3 知识速查、S4 天气推荐、S5 茶馆搜索、S6 每日一茶、S8 品鉴笔记)

## 开发流程
严格遵循 @CLAUDE_CODE_GUIDE.md 中定义的 “Issue → 分支 → 开发 → 测试 → PR → 审查 → 合并” 闭环。
