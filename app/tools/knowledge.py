# 本模块负责：茶知识问答工具 (S3)，优先检索本地知识库，支持 Tavily 联网降级

import httpx
from langchain.tools import tool

from app.retrieval.kb_service import KnowledgeBaseService
from app.utils.config import Config
from app.utils.logger import get_logger

logger = get_logger(__name__)


@tool
def search_tea_knowledge(query: str, use_web: bool = False) -> str:
    """搜索茶知识。优先检索本地知识库，若无结果或需联网则调用 Tavily。
    参数:
        query: 用户的知识查询文本
        use_web: 是否强制使用联网搜索
    返回:
        知识片段文本
    """
    logger.info(f"S3 知识检索: query={query[:50]}, use_web={use_web}")

    if not use_web:
        try:
            kb = KnowledgeBaseService()
            results = kb.hybrid_search(
                query, top_k=3, dense_weight=0.6, bm25_weight=0.4
            )
            if results:
                return "\n\n".join(results)
        except Exception as e:
            logger.error(f"本地知识库检索失败: {e}")

    if use_web and Config.TAVILY_API_KEY:
        try:
            resp = httpx.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": Config.TAVILY_API_KEY,
                    "query": query,
                    "search_depth": "basic",
                },
                timeout=15.0,
            )
            resp.raise_for_status()
            results = resp.json().get("results", [])
            if results:
                web_content = "\n\n".join(r["content"] for r in results[:3])
                return f"以下信息来自网络搜索结果：\n\n{web_content}"
        except Exception as e:
            logger.error(f"Tavily 搜索失败: {e}")
            return f"联网搜索暂不可用（{e}），以下为本地知识库结果或通用建议。"

    if not use_web and Config.TAVILY_API_KEY:
        return "本地知识库未找到相关内容。如果您需要，可以告诉我开启联网搜索。"
    return "未找到相关茶知识，请尝试换一种方式提问。"
