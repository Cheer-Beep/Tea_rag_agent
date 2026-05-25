# 本模块负责：知识库入库脚本，将 data/processed/ 下的 Markdown 文件向量化存入 ChromaDB，支持增量更新

import os
import hashlib
import sys

# 确保项目根目录在 sys.path 中
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from langchain_core.documents import Document
from langchain_text_splitters import MarkdownTextSplitter
from langchain_community.vectorstores import Chroma

from app.llm.factory import get_embedding
from app.utils.config import Config
from app.utils.paths import get_abs_path
from app.utils.logger import get_logger

logger = get_logger(__name__)

PROCESSED_DIR = get_abs_path("data/processed")
EXCLUDE_DIRS = {"configs"}
CHROMA_COLLECTION = "tea_knowledge"
CHUNK_SIZE = 500
CHUNK_OVERLAP = 100
HASH_FILE = get_abs_path("data/processed/.ingest_hash")


def compute_file_hash(file_path: str) -> str:
    with open(file_path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def load_previous_hashes() -> dict[str, str]:
    if not os.path.exists(HASH_FILE):
        return {}
    hashes = {}
    with open(HASH_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                parts = line.split(" ", 1)
                if len(parts) == 2:
                    hashes[parts[0]] = parts[1]
    return hashes


def save_current_hashes(hashes: dict[str, str]) -> None:
    os.makedirs(os.path.dirname(HASH_FILE), exist_ok=True)
    with open(HASH_FILE, "w", encoding="utf-8") as f:
        for path, h in hashes.items():
            f.write(f"{path} {h}\n")


def get_all_md_files(root_dir: str, exclude_dirs: set[str]) -> list[str]:
    md_files = []
    for dirpath, dirnames, filenames in os.walk(root_dir):
        dirnames[:] = [d for d in dirnames if d not in exclude_dirs]
        for fname in filenames:
            if fname.endswith(".md"):
                md_files.append(os.path.join(dirpath, fname))
    return md_files


def ingest() -> tuple[int, int]:
    logger.info("==================== 知识库入库开始 ====================")

    embedding = get_embedding()
    vectorstore = Chroma(
        collection_name=CHROMA_COLLECTION,
        embedding_function=embedding,
        persist_directory=Config.CHROMA_PERSIST_DIR,
    )

    md_files = get_all_md_files(PROCESSED_DIR, EXCLUDE_DIRS)
    logger.info(f"扫描到 {len(md_files)} 个 Markdown 文件")

    previous_hashes = load_previous_hashes()
    current_hashes: dict[str, str] = {}
    new_docs: list = []  # list[Document]
    removed_files: list[str] = []

    splitter = MarkdownTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)

    for file_path in md_files:
        file_hash = compute_file_hash(file_path)
        current_hashes[file_path] = file_hash

        if file_path not in previous_hashes or previous_hashes[file_path] != file_hash:
            logger.info(f"检测到变更，处理文件: {file_path}")
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    text = f.read()
                doc = Document(page_content=text, metadata={"source": file_path, "filename": os.path.basename(file_path)})
                chunks = splitter.split_documents([doc])
                for chunk in chunks:
                    chunk.metadata["source"] = file_path
                    chunk.metadata["filename"] = os.path.basename(file_path)
                new_docs.extend(chunks)
                logger.info(f"    -> {len(chunks)} 个分块")
            except Exception as e:
                logger.error(f"处理文件失败 {file_path}: {e}")
        else:
            logger.debug(f"文件无变更，跳过: {file_path}")

    for old_path in previous_hashes:
        if old_path not in current_hashes:
            removed_files.append(old_path)
            logger.info(f"文件已删除，将从向量库移除: {old_path}")

    if removed_files:
        all_data = vectorstore.get()
        ids_to_delete = [
            doc_id for doc_id, meta in zip(all_data["ids"], all_data["metadatas"])
            if meta is not None and meta.get("source") in removed_files
        ]
        if ids_to_delete:
            vectorstore.delete(ids_to_delete)
            logger.info(f"已从向量库移除 {len(ids_to_delete)} 个文档")

    if new_docs:
        logger.info(f"正在入库 {len(new_docs)} 个分块...")
        vectorstore.add_documents(new_docs)
        logger.info("入库完成")
    else:
        logger.info("无新增或变更文档，跳过入库")

    vectorstore.persist()
    save_current_hashes(current_hashes)

    logger.info("==================== 知识库入库结束 ====================")
    return len(new_docs), len(removed_files)


if __name__ == "__main__":
    added, removed = ingest()
    logger.info(f"新增/更新文档分块数: {added}")
    logger.info(f"移除文件数: {removed}")
