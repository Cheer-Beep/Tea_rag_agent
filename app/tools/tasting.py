# 本模块负责：品鉴引导工具 (S8)，引导用户品鉴茶叶并生成结构化品鉴笔记

from langchain.tools import tool

from app.llm.factory import get_llm
from app.utils.logger import get_logger

logger = get_logger(__name__)

TASTING_PROMPT_TEMPLATE = """你是一位茶道品鉴导师。请基于以下信息生成品鉴引导和结构化笔记。

茶品名称：{tea_name}
冲泡参数：{brewing_params}
用户描述：{user_description}

请分步引导用户品鉴（干茶→香气→汤色→滋味→回甘→综合感受），最后生成一份结构化笔记。如果某些步骤用户还没有描述，温和引导他们补充。"""


@tool
def tasting_guide(user_description: str, tea_name: str, brewing_params: str = "") -> str:
    """基于用户的品鉴描述，生成结构化的品鉴引导和笔记。
    参数:
        user_description: 用户对当前茶的口感、感受描述（口语化）
        tea_name: 正在品鉴的茶品名称
        brewing_params: 当前的冲泡参数（选填），如'盖碗 100℃ 10s出汤'
    返回:
        品鉴引导文本 + 结构化品鉴笔记
    """
    logger.info(f"S8 品鉴引导: tea={tea_name}")

    try:
        llm = get_llm(temperature=0.5)
        prompt = TASTING_PROMPT_TEMPLATE.format(
            tea_name=tea_name,
            brewing_params=brewing_params or "未提供",
            user_description=user_description,
        )
        response = llm.invoke(prompt)
        return str(response.content)
    except Exception as e:
        logger.error(f"品鉴引导生成失败: {e}")
        return (
            f"品鉴引导暂不可用（{e}）。\n"
            f"您可以先自行感受：先看干茶条索，再闻香气，最后品滋味和回甘。"
        )
