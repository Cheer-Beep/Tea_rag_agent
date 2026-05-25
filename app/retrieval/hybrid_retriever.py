# 本模块负责：混合检索器，组合稠密向量检索和 BM25 关键词检索，通过 RRF 融合

from langchain_classic.retrievers import EnsembleRetriever
from langchain_community.retrievers import BM25Retriever
from langchain_community.vectorstores import Chroma
from chromadb import PersistentClient

from app.llm.factory import get_embedding
from app.utils.config import Config
from app.utils.logger import get_logger

logger = get_logger(__name__)


def build_hybrid_retriever(
    collection_name: str = "tea_knowledge",
    top_k: int = 10,
    dense_weight: float = 0.5,
    bm25_weight: float = 0.5,
):
    """构建混合检索器，稠密向量 + BM25 + RRF 融合"""
    client = PersistentClient(path=Config.CHROMA_PERSIST_DIR)
    vectorstore = Chroma(
        client=client,
        collection_name=collection_name,
        embedding_function=get_embedding(),
    )
    dense_retriever = vectorstore.as_retriever(search_kwargs={"k": top_k})

    all_docs = vectorstore.get().get("documents", [])
    if not all_docs:
        logger.warning(f"向量库 {collection_name} 为空，BM25 检索器将返回空结果")

    bm25_retriever = BM25Retriever.from_texts(
        all_docs,
        preprocess_func=lambda x: x,
    )
    bm25_retriever.k = top_k

    hybrid_retriever = EnsembleRetriever(
        retrievers=[dense_retriever, bm25_retriever],
        weights=[dense_weight, bm25_weight],
    )
    logger.info(
        f"混合检索器初始化完成, collection={collection_name}, "
        f"weights=[{dense_weight}, {bm25_weight}]"
    )
    return hybrid_retriever
