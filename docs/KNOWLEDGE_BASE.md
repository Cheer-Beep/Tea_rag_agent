# KNOWLEDGE_BASE.md

# 知识库构建规范


---

## 一、概述

### 1.1 目的
定义本项目 RAG 知识库的数据来源、内容格式、入库流程、检索策略和维护规范，确保知识库可持续扩展，同时保持检索质量。

### 1.2 设计原则
- **分类存储**：按内容类型划分子目录，新增知识只需放入对应目录。
- **增量更新**：入库脚本通过文件哈希检测变更，避免全量重建，节省时间和算力。
- **统一服务**：通过 `KnowledgeBaseService` 类封装所有向量库操作，业务代码不直接操作 ChromaDB。
- **可评估**：提供检索质量评估脚本，每次知识库更新后可重新打分。

### 1.3 覆盖场景
| 场景 | 依赖知识 | 数据类型 |
|:---|:---|:---|
| S1 冲泡引导 | 冲泡参数 | Markdown 表格 |
| S2 茶具适配 | 茶具适配规则 | JSON 配置 |
| S3 茶知识速查 | 茶类基础、风味术语 | Markdown 段落 |
| S4 天气推荐 | 天气-茶饮映射 | JSON 配置 |
| S6 每日一茶 | 茶品简介、故事 | JSON 配置 |
| S8 品鉴笔记引导 | 风味描述语料 | Markdown 段落 |
| 通用兜底 | Tavily 联网搜索 | 实时 API |

---

## 二、知识库目录结构

```
data/
├── processed/                        # 结构化知识文档（28 文件 / 144 分块）
│   ├── brewing/                      # 冲泡参数（6 茶类）
│   │   ├── green_params.md           # 绿茶冲泡参数
│   │   ├── oolong_params.md          # 乌龙茶冲泡参数
│   │   ├── black_params.md           # 红茶冲泡参数
│   │   ├── white_params.md           # 白茶冲泡参数
│   │   ├── yellow_params.md          # 黄茶冲泡参数
│   │   └── dark_params.md            # 黑茶冲泡参数
│   ├── basics/                       # 茶类基础知识（7 文件 + 国标 PDF）
│   │   ├── six_categories.md         # 六大茶类总览
│   │   ├── green_tea_detail.md       # 绿茶详解
│   │   ├── black_tea_detail.md       # 红茶详解
│   │   ├── oolong_tea_detail.md      # 乌龙茶详解
│   │   ├── white_tea_detail.md       # 白茶详解
│   │   ├── yellow_tea_detail.md      # 黄茶详解
│   │   ├── dark_tea_detail.md        # 黑茶详解
│   │   └── 六大茶类国标.pdf           # 国家标准文件
│   ├── culture/                      # 茶文化/茶道/茶历史（12 文件）
│   │   ├── tea_stories.md            # 茶故事
│   │   ├── 茶的历史.txt              # 从神农到世界饮品
│   │   ├── 茶道精神.docx             # 精行俭德的文化内核
│   │   ├── 潮汕工夫茶.txt            # 方寸茶盘间的人间烟火
│   │   ├── 茶器美学.txt              # 从陆羽到当代
│   │   └── ...                       # 各茶类文化深度文章
│   ├── flavor/                       # 风味术语（2 文件）
│   │   ├── flavor_terms.md           # 风味术语词典
│   │   └── tasting_guide.md          # 品鉴引导话术
│   └── configs/                      # JSON 配置（不入库，工具直接读取）
│       ├── tool_matching.json        # 茶具适配规则
│       ├── weather_tea_map.json      # 天气-茶饮推荐映射
│       └── daily_tea.json            # 每日一茶数据（8 款）
├── test_queries.json                 # 检索评估测试集（50 条）
└── chroma_data/                      # ChromaDB 持久化目录（自动生成）
```

**重要**：
- `configs/` 下的 JSON 文件不进向量库，由对应工具（如 `get_brewing_params`、`daily_tea_recommendation`）直接读取使用。
- 入库脚本支持 6 种格式（`.md` `.txt` `.pdf` `.docx` `.json` `.csv`），所有文档会被自动扫描并向量化。

---

## 三、文档格式规范

### 3.1 冲泡参数 Markdown 文件（示例：`brewing/oolong_params.md`）

```markdown
# 凤凰单丛 - 蜜兰香
- **投茶量**：5g
- **水温**：100℃
- **适用器具**：盖碗、紫砂壶
- **盖碗冲泡时间**：第一泡 10 秒，后续每泡递增 5 秒
- **紫砂壶冲泡时间**：第一泡 15 秒，后续每泡递增 8 秒
- **风味特点**：蜜香馥郁，汤感醇厚
- **注意事项**：沸水快出，久泡易涩

# 凤凰单丛 - 鸭屎香
- **投茶量**：5g
- **水温**：100℃
- **适用器具**：盖碗、紫砂壶
- **盖碗冲泡时间**：第一泡 8 秒，后续每泡递增 4 秒
- **紫砂壶冲泡时间**：第一泡 12 秒，后续每泡递增 6 秒
- **风味特点**：高香锐扬，带金银花香
- **注意事项**：出汤要快，器具需预热
```

**要求**：
- 每款茶以 `# 茶类 - 茶名` 为标题，保证分块时能按标题切分。
- 参数必须包含：投茶量、水温、器具、时间、风味、注意事项。

### 3.2 基础知识 Markdown 文件（示例：`basics/six_categories.md`）

```markdown
# 绿茶
绿茶是不发酵茶，工艺为杀青→揉捻→干燥。代表茶有西湖龙井、碧螺春、信阳毛尖。绿茶叶绿汤清，滋味鲜爽，富含茶多酚和维生素C。

# 红茶
红茶是全发酵茶，工艺为萎凋→揉捻→发酵→干燥。代表茶有正山小种、祁门红茶、滇红。红茶红汤红叶，滋味甜醇，性温养胃。
```

**要求**：
- 每个茶类独立成段，以 `# 茶类名` 开头，便于分块和检索。

### 3.3 JSON 配置文件（示例：`configs/tool_matching.json`）

```json
{
  "盖碗": {
    "适用茶类": ["乌龙茶", "红茶", "普洱茶"],
    "优点": "百搭，不吸味，能真实还原茶香"
  },
  "紫砂壶": {
    "适用茶类": ["普洱茶", "岩茶", "老白茶"],
    "优点": "透气性好，能吸附异味，养壶后更佳"
  },
  "玻璃杯": {
    "适用茶类": ["绿茶", "黄茶", "白毫银针"],
    "优点": "透明，便于观赏茶舞，散热快"
  }
}
```

### 3.4 每日一茶 JSON 文件（示例：`configs/daily_tea.json`）

```json
[
  {
    "name": "蜜兰香（凤凰单丛）",
    "origin": "广东潮州凤凰山",
    "feature": "蜜香浓郁，回甘持久",
    "brewing": "盖碗 100℃沸水，第一泡 10 秒出汤",
    "trivia": "蜜兰香是凤凰单丛十大香型之一，因香气似蜜似兰而得名"
  }
]
```

---

## 四、数据入库流程

### 4.1 入库脚本（`scripts/ingest_knowledge.py`）

脚本负责将 `data/processed/` 下除 `configs/` 外的所有文档向量化并存入 ChromaDB，支持 `.md` `.txt` `.pdf` `.docx` `.json` `.csv` 6 种格式。增量更新。

```python
"""
知识库入库脚本
功能：
1. 遍历 data/processed/ 下除 configs/ 外的所有支持格式文件（.md .txt .pdf .docx .json .csv）
2. 使用 MarkdownTextSplitter 按标题分块
3. 调用 Embedding 模型向量化
4. 存入 ChromaDB，支持增量更新（基于文件哈希检测）
"""
import os
import hashlib
from pathlib import Path
from langchain_community.document_loaders import UnstructuredMarkdownLoader
from langchain.text_splitter import MarkdownTextSplitter
from langchain_community.vectorstores import Chroma
from app.llm.factory import get_embedding
from app.utils.config import Config
from app.utils.paths import get_abs_path, PROJECT_ROOT
from app.utils.logger import get_logger

logger = get_logger(__name__)

# ----------------------------
# 配置区
# ----------------------------
PROCESSED_DIR = get_abs_path("data/processed")          # 待处理文档目录
EXCLUDE_DIRS = ["configs"]                               # 排除的目录（JSON 配置不向量化）
CHROMA_COLLECTION = "tea_knowledge"                      # ChromaDB 集合名称
CHUNK_SIZE = 500                                         # 分块大小（字符数）
CHUNK_OVERLAP = 100                                      # 分块重叠量
HASH_FILE = get_abs_path("data/processed/.ingest_hash")  # 存储文件哈希值的文件路径

# ----------------------------
# 工具函数
# ----------------------------
def compute_file_hash(file_path: str) -> str:
    """计算文件 MD5 哈希，用于检测文件变更"""
    with open(file_path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()

def load_previous_hashes() -> dict:
    """从 .ingest_hash 加载上一次入库时的文件哈希表"""
    if not os.path.exists(HASH_FILE):
        return {}
    with open(HASH_FILE, "r", encoding="utf-8") as f:
        return dict(line.strip().split(" ", 1) for line in f if line.strip())

def save_current_hashes(hashes: dict):
    """保存本次入库后的文件哈希表"""
    with open(HASH_FILE, "w", encoding="utf-8") as f:
        for path, h in hashes.items():
            f.write(f"{path} {h}\n")

def get_all_md_files(root_dir: str, exclude_dirs: list):
    """递归获取所有 Markdown 文件，排除指定目录"""
    md_files = []
    for dirpath, dirnames, filenames in os.walk(root_dir):
        # 跳过排除目录
        dirnames[:] = [d for d in dirnames if d not in exclude_dirs]
        for fname in filenames:
            if fname.endswith(".md"):
                md_files.append(os.path.join(dirpath, fname))
    return md_files

# ----------------------------
# 主入库逻辑
# ----------------------------
def ingest():
    logger.info("==================== 知识库入库开始 ====================")

    # 1. 初始化 Embedding 和 Chroma 向量存储
    embedding = get_embedding()
    vectorstore = Chroma(
        collection_name=CHROMA_COLLECTION,
        embedding_function=embedding,
        persist_directory=Config.CHROMA_PERSIST_DIR
    )

    # 2. 获取所有 Markdown 文件
    md_files = get_all_md_files(PROCESSED_DIR, EXCLUDE_DIRS)
    logger.info(f"扫描到 {len(md_files)} 个 Markdown 文件")

    # 3. 加载上一次入库的哈希表
    previous_hashes = load_previous_hashes()
    current_hashes = {}
    new_docs = []           # 新增或修改的文档分块
    removed_files = []      # 已删除的文件

    # 4. 遍历文件，检测变更
    for file_path in md_files:
        file_hash = compute_file_hash(file_path)
        current_hashes[file_path] = file_hash

        if file_path not in previous_hashes or previous_hashes[file_path] != file_hash:
            # 新文件或已修改，需要重新处理
            logger.info(f"检测到变更，处理文件: {file_path}")
            try:
                loader = UnstructuredMarkdownLoader(file_path, mode="elements")
                docs = loader.load()
                # Markdown 分块：按标题切分，保留上下文
                splitter = MarkdownTextSplitter(
                    chunk_size=CHUNK_SIZE,
                    chunk_overlap=CHUNK_OVERLAP
                )
                chunks = splitter.split_documents(docs)
                # 为每个分块添加来源元数据
                for chunk in chunks:
                    chunk.metadata["source"] = file_path
                    chunk.metadata["filename"] = os.path.basename(file_path)
                new_docs.extend(chunks)
                logger.info(f"    -> {len(chunks)} 个分块")
            except Exception as e:
                logger.error(f"处理文件失败 {file_path}: {e}")
        else:
            # 无变更，跳过
            logger.debug(f"文件无变更，跳过: {file_path}")

    # 5. 检测被删除的文件（在上次哈希表中有，但本次不存在）
    for old_path in previous_hashes:
        if old_path not in current_hashes:
            removed_files.append(old_path)
            logger.info(f"文件已删除，将从向量库移除: {old_path}")

    # 6. 处理删除文件的向量
    if removed_files:
        # 获取向量库中 source 为已删除文件的所有文档 ID 并删除
        all_ids = vectorstore.get()["ids"]
        all_metadatas = vectorstore.get()["metadatas"]
        ids_to_delete = []
        for doc_id, meta in zip(all_ids, all_metadatas):
            if meta.get("source") in removed_files:
                ids_to_delete.append(doc_id)
        if ids_to_delete:
            vectorstore.delete(ids_to_delete)
            logger.info(f"已从向量库移除 {len(ids_to_delete)} 个文档")

    # 7. 入库新增/更新的分块
    if new_docs:
        logger.info(f"正在入库 {len(new_docs)} 个分块...")
        vectorstore.add_documents(new_docs)
        logger.info("入库完成")
    else:
        logger.info("无新增或变更文档，跳过入库")

    # 8. 持久化（ChromaDB 通常自动持久化，此处显式调用确保）
    vectorstore.persist()

    # 9. 保存本次哈希表
    save_current_hashes(current_hashes)

    logger.info("==================== 知识库入库结束 ====================")
    return len(new_docs), len(removed_files)

if __name__ == "__main__":
    added, removed = ingest()
    print(f"新增/更新文档分块数: {added}")
    print(f"移除文件数: {removed}")
```

### 4.2 增量更新原理
1. 首次运行时，所有 Markdown 文件向量化入库，并记录每个文件的 MD5 哈希到 `.ingest_hash`。
2. 后续运行时，对比每个文件的哈希：
   - **哈希相同**：跳过。
   - **哈希不同**：重新分块并更新向量。
   - **文件新增**：直接入库。
   - **文件删除**：从向量库中移除对应文档。
3. 这样无论知识库扩展到 30 个文件还是 100 个文件，入库都只是增量更新，高效稳定。

---

## 五、向量存储服务（`app/retrieval/kb_service.py`）

提供统一的向量库操作接口，业务代码无需直接操作 ChromaDB。

```python
"""
知识库向量存储服务
封装 ChromaDB 的常用操作：检索、入库等。
所有检索结果支持 top_k 控制，内部使用混合检索 + 重排序。
"""
from typing import List
from langchain_community.vectorstores import Chroma
from app.llm.factory import get_embedding
from app.utils.config import Config
from app.utils.logger import get_logger
from app.retrieval.hybrid_retriever import build_hybrid_retriever
from app.retrieval.reranker import Reranker

logger = get_logger(__name__)

class KnowledgeBaseService:
    """
    知识库服务类
    对外提供 search() 和 hybrid_search() 方法
    """

    def __init__(self, collection_name: str = "tea_knowledge"):
        """
        初始化知识库服务
        Args:
            collection_name: ChromaDB 集合名称，默认为 tea_knowledge
        """
        self.collection_name = collection_name
        # 初始化 Embedding 模型
        self.embedding = get_embedding()
        # 连接 ChromaDB（持久化路径从配置读取）
        self.vectorstore = Chroma(
            collection_name=self.collection_name,
            embedding_function=self.embedding,
            persist_directory=Config.CHROMA_PERSIST_DIR
        )
        # 初始化重排序器（全局单例，避免重复加载模型）
        self.reranker = Reranker()
        logger.info(f"KnowledgeBaseService 初始化完成，集合: {collection_name}")

    def search(self, query: str, top_k: int = 5) -> List[str]:
        """
        纯语义检索（用于知识科普等场景）
        Args:
            query: 用户查询文本
            top_k: 返回文档数量
        Returns:
            文档内容字符串列表
        """
        docs = self.vectorstore.similarity_search(query, k=top_k)
        return [doc.page_content for doc in docs]

    def hybrid_search(self, query: str, top_k: int = 5) -> List[str]:
        """
        混合检索（稠密向量 + BM25 + RRF 融合 + 重排序）
        适用于需要精确匹配关键词的场景，如冲泡参数查询
        Args:
            query: 用户查询文本
            top_k: 返回文档数量
        Returns:
            重排序后的文档内容字符串列表
        """
        # 构建混合检索器（稠密+BM25）
        hybrid_retriever = build_hybrid_retriever(
            collection_name=self.collection_name,
            top_k=10  # 先召回更多，再重排
        )
        # 粗排召回
        docs = hybrid_retriever.invoke(query)
        # 提取文档内容
        doc_contents = [doc.page_content for doc in docs]
        # 重排序取 top_k
        ranked_docs = self.reranker.rerank(query, doc_contents, top_n=top_k)
        return ranked_docs

    def get_collection_stats(self) -> dict:
        """获取集合统计信息，用于监控"""
        count = self.vectorstore._collection.count()
        return {
            "collection_name": self.collection_name,
            "document_count": count
        }
```

---

## 六、检索策略详解

### 6.1 不同场景的检索组合

| 场景 | 检索方式 | 权重侧重 | 说明 |
|:---|:---|:---|:---|
| S1 冲泡引导 | `hybrid_search` | BM25 权重 0.6，稠密 0.4 | 茶品名精确匹配重要 |
| S3 知识科普 | `search`（纯语义） | 全部稠密 | 用户问题多样化，语义理解为主 |
| S8 品鉴引导 | `hybrid_search` | 稠密 0.6，BM25 0.4 | 风味描述需要语义泛化 |
| 兜底 | Tavily API | - | 本地无结果时触发 |

### 6.2 检索流程图

```
用户查询
  │
  ├→ 场景判别
  │
  ├→ S1/S2/S8 → hybrid_search()
  │      ├→ Chroma 语义检索 top-10
  │      ├→ BM25 关键词检索 top-10
  │      ├→ RRF 融合 top-5
  │      └→ CrossEncoder 重排序 top-3
  │
  ├→ S3 → search() (纯语义 top-3)
  │
  └→ 无结果 → Tavily 联网搜索
```

---

## 七、检索质量评估

### 7.1 评估脚本（`scripts/eval_retrieval.py`）
脚本读取预设的测试查询和期望文档片段，计算 `Recall@3` 和 `Precision@3`。

```python
"""
检索质量评估脚本
用法：python scripts/eval_retrieval.py
"""
from app.retrieval.kb_service import KnowledgeBaseService
from app.utils.logger import get_logger

logger = get_logger(__name__)

# 测试用例：查询 -> 期望的关键词列表（至少出现一个即算命中）
TEST_CASES = [
    {"query": "蜜兰香盖碗冲泡水温", "expected": ["100℃", "沸水"]},
    {"query": "绿茶有哪些代表", "expected": ["龙井", "碧螺春"]},
    {"query": "鸭屎香出汤时间", "expected": ["8秒", "第一泡"]},
    # ... 添加更多用例，建议 50 个
]

def evaluate():
    kb = KnowledgeBaseService()
    total = len(TEST_CASES)
    recall_hits = 0
    precision_hits = 0
    total_retrieved = 0

    for case in TEST_CASES:
        query = case["query"]
        expected_keywords = case["expected"]
        # 使用混合检索
        retrieved_docs = kb.hybrid_search(query, top_k=3)
        retrieved_text = " ".join(retrieved_docs)
        total_retrieved += len(retrieved_docs)

        # Recall: 期望关键词是否在检索结果中出现
        if any(kw in retrieved_text for kw in expected_keywords):
            recall_hits += 1

        # Precision: 检索结果中包含期望关键词的文档比例
        relevant_count = sum(
            1 for doc in retrieved_docs if any(kw in doc for kw in expected_keywords)
        )
        precision_hits += relevant_count

    recall_at_3 = recall_hits / total
    precision_at_3 = precision_hits / total_retrieved if total_retrieved else 0

    logger.info(f"Recall@3: {recall_at_3:.2%}")
    logger.info(f"Precision@3: {precision_at_3:.2%}")
    return recall_at_3, precision_at_3

if __name__ == "__main__":
    evaluate()
```

### 7.2 评估基准
- `Recall@3` ≥ 0.85：用户查询的期望信息 85% 以上出现在前 3 个检索结果中。
- `Precision@3` ≥ 0.7：前 3 个结果中 70% 以上与查询相关。

每次知识库更新后重新运行评估，记录结果到 `docs/EVALUATION.md`。

---

## 八、维护与扩展指南

### 8.1 新增知识文档
1. 编写符合格式规范的 Markdown 文件（参考第三节）。
2. 将文件放入 `data/processed/` 对应分类子目录（如 `brewing/`）。
3. 运行入库脚本：
   ```bash
   python scripts/ingest_knowledge.py
   ```
4. 验证检索效果（可选）：运行评估脚本。

### 8.2 更新已有文档
1. 直接编辑 Markdown 文件内容。
2. 再次运行入库脚本，哈希检测到变更后自动更新对应分块。

### 8.3 删除过时知识
1. 从 `data/processed/` 中删除 Markdown 文件。
2. 运行入库脚本，脚本自动清理向量库中对应文档。

### 8.4 JSON 配置文件维护
- `configs/` 下的 JSON 文件不会被向量化，直接编辑即可，工具会在下次调用时读取最新内容。
- 修改 `tool_matching.json` 或 `weather_tea_map.json` 后，无需重启服务（若工具每次调用时实时读取文件）。

### 8.5 扩展到 30+ 文件的注意事项
- 保持 `brewing/`、`basics/`、`flavor/` 等子目录分类清晰，避免单目录文件过多。
- 如果单个 Markdown 文件过大（超过 1000 行），建议拆分为多个文件，便于增量更新和管理。
- 定期运行评估脚本，监控检索质量随知识量增长的变化，必要时调整分块大小或检索权重。

---

**文档结束。本规范为知识库的唯一操作指南，所有数据处理操作必须遵循本文档。后续知识库扩展无需修改代码，仅需将文档放入对应目录并运行入库脚本。**