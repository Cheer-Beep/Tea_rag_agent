# 本模块负责：检索管线，包括混合检索、重排序和知识库统一服务接口

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.retrieval.reranker import Reranker

_reranker: "Reranker | None" = None


def get_reranker() -> "Reranker":
    """Reranker 全局单例，确保整个进程只有一个 CrossEncoder 实例（~1.1GB）"""
    global _reranker
    if _reranker is None:
        from app.retrieval.reranker import Reranker

        _reranker = Reranker()
    return _reranker
