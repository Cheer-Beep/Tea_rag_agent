# 本模块负责：CrossEncoder 重排序器，对检索结果进行精排取 Top-N

from sentence_transformers import CrossEncoder
from app.utils.logger import get_logger

logger = get_logger(__name__)


class Reranker:
    """CrossEncoder 重排序器，单例使用（通过 get_reranker() 获取）"""

    def __init__(self, model_name: str = "BAAI/bge-reranker-base"):
        logger.info(f"加载重排序模型: {model_name}")
        self.model = CrossEncoder(model_name)
        logger.info(f"重排序模型加载完成: {model_name}")

    def rerank(self, query: str, docs: list[str], top_n: int = 3) -> list[str]:
        """对文档列表重排序，返回 Top-N 文档内容"""
        pairs = [[query, doc] for doc in docs]
        scores = self.model.predict(pairs)
        ranked = sorted(zip(docs, scores), key=lambda x: x[1], reverse=True)
        return [doc for doc, _ in ranked[:top_n]]
