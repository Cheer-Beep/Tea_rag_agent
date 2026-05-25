# 本模块负责：冲泡参数检索工具 (S1)，根据茶品名和器具返回定制冲泡步骤

from langchain.tools import tool

from app.retrieval.kb_service import KnowledgeBaseService
from app.utils.logger import get_logger

logger = get_logger(__name__)


@tool
def get_brewing_params(tea_name: str, tool_type: str = "盖碗") -> str:
    """根据茶品名称和器具类型，获取定制冲泡参数（水温、茶水比、出汤时间等）。
    参数:
        tea_name: 茶品名称，如"蜜兰香"、"鸭屎香"、"西湖龙井"
        tool_type: 冲泡器具，如"盖碗"、"紫砂壶"、"玻璃杯"、"马克杯"
    返回:
        结构化的冲泡参数文本
    """
    logger.info(f"S1 冲泡检索: tea={tea_name}, tool={tool_type}")

    try:
        kb = KnowledgeBaseService()
        query = f"{tea_name} {tool_type} 冲泡参数"
        results = kb.hybrid_search(
            query, top_k=3, dense_weight=0.4, bm25_weight=0.6
        )
        if not results:
            return (
                f"暂时没有「{tea_name}」的精确冲泡参数，"
                f"建议参考同茶类的通用参数。您可以告诉我茶类（如乌龙茶/绿茶），"
                f"我为您提供通用冲泡框架。"
            )
        return "\n\n".join(results)
    except Exception as e:
        logger.error(f"S1 冲泡检索失败: {e}")
        return f"冲泡参数检索暂时不可用，请稍后重试。错误: {e}"
