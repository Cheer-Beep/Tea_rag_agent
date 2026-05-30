# 本模块负责：知识库统一服务接口，封装检索操作，业务代码通过此类访问知识库

from langchain_chroma import Chroma
from chromadb import PersistentClient

from app.llm.factory import get_embedding
from app.retrieval import get_reranker
from app.retrieval.hybrid_retriever import build_hybrid_retriever
from app.utils.config import Config
from app.utils.logger import get_logger

logger = get_logger(__name__)


class KnowledgeBaseService:
    """知识库服务类，对外提供 search() 和 hybrid_search() 方法"""

    def __init__(self, collection_name: str = "tea_knowledge"):
        self.collection_name = collection_name
        self.embedding = get_embedding()
        client = PersistentClient(path=Config.CHROMA_PERSIST_DIR)
        self.vectorstore = Chroma(
            client=client,
            collection_name=collection_name,
            embedding_function=self.embedding,
        )
        logger.info(f"KnowledgeBaseService 初始化完成，集合: {collection_name}")

    def search(self, query: str, top_k: int = 5) -> list[str]:
        """纯语义检索，适用于知识科普场景"""
        docs = self.vectorstore.similarity_search(query, k=top_k)
        return [doc.page_content for doc in docs]

    def hybrid_search(
        self,
        query: str,
        top_k: int = 5,
        dense_weight: float = 0.5,
        bm25_weight: float = 0.5,
    ) -> list[str]:
        """混合检索（稠密+BM25+RRF融合）+ CrossEncoder 重排序"""
        hybrid_retriever = build_hybrid_retriever(
            collection_name=self.collection_name,
            top_k=25,  # 粗排取 25 个候选，给 CrossEncoder 足够区分空间
            dense_weight=dense_weight,
            bm25_weight=bm25_weight,
        )
        docs = hybrid_retriever.invoke(query)
        doc_contents = [doc.page_content for doc in docs]

        reranker = get_reranker()
        ranked_docs = reranker.rerank(query, doc_contents, top_n=top_k)
        return ranked_docs

    def get_collection_stats(self) -> dict:
        """获取集合统计信息"""
        count = self.vectorstore._collection.count()
        return {
            "collection_name": self.collection_name,
            "document_count": count,
        }


# 全局单例，避免每次工具调用都重建 ChromaDB 连接和 BM25 索引
_kb_service: "KnowledgeBaseService | None" = None


def get_kb_service(collection_name: str = "tea_knowledge") -> "KnowledgeBaseService":
    """KnowledgeBaseService 全局单例"""
    global _kb_service
    if _kb_service is None:
        _kb_service = KnowledgeBaseService(collection_name)
    return _kb_service
