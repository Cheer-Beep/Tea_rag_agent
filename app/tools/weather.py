# 本模块负责：天气茶饮推荐工具 (S4)，根据天气状况推荐适宜的茶类

import httpx
from langchain.tools import tool

from app.utils.config import Config
from app.utils.logger import get_logger

logger = get_logger(__name__)

WEATHER_TEA_MAP: dict[str, list[str]] = {
    "晴": ["绿茶", "新白茶", "轻发酵乌龙"],
    "多云": ["乌龙茶", "黄茶"],
    "阴": ["茉莉花茶", "高香乌龙"],
    "雨": ["熟普", "红茶", "老白茶"],
    "雪": ["熟普", "老茶头", "红茶"],
    "雾": ["红茶", "熟普"],
}


@tool
def get_weather_recommendation(city: str = "北京") -> str:
    """获取指定城市的天气信息，并根据天气推荐今日适合的茶类。
    参数:
        city: 城市名称，如'北京'、'上海'、'杭州'
    返回:
        天气信息 + 推荐茶品列表
    """
    logger.info(f"S4 天气推荐: city={city}")

    if not Config.WEATHER_API_KEY:
        return "天气服务未配置，请在 .env 中设置 WEATHER_API_KEY。"

    try:
        resp = httpx.get(
            f"https://wttr.in/{city}?format=%C+%t",
            timeout=10.0,
        )
        resp.raise_for_status()
        weather_info = resp.text.strip()
    except Exception as e:
        logger.error(f"天气 API 请求失败: {e}")
        return (
            f"天气服务暂不可用（{e}）。"
            f"今日建议尝试红茶或熟普——通用暖身推荐，适合大多数天气。"
        )

    recommended: list[str] = []
    for key, teas in WEATHER_TEA_MAP.items():
        if key in weather_info:
            recommended = teas
            break

    if not recommended:
        recommended = ["红茶", "熟普"]

    return (
        f"{city} 今日天气: {weather_info}。\n"
        f"推荐茶类: {', '.join(recommended)}。\n"
        f"如需某款茶的具体冲泡参数，请告诉我茶名和器具。"
    )
