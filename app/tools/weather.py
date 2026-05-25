# 本模块负责：天气茶饮推荐工具 (S4)，通过高德天气 API 获取实时天气并推荐茶类

import httpx
from langchain.tools import tool

from app.utils.config import Config
from app.utils.logger import get_logger

logger = get_logger(__name__)

WEATHER_TEA_MAP: dict[str, list[str]] = {
    "晴":   ["绿茶", "新白茶", "轻发酵乌龙"],
    "多云": ["乌龙茶", "黄茶"],
    "阴":   ["茉莉花茶", "高香乌龙"],
    "雨":   ["熟普", "红茶", "老白茶"],
    "雪":   ["熟普", "老茶头", "红茶"],
    "雾":   ["红茶", "熟普"],
    "霾":   ["熟普", "红茶", "老白茶"],
    "沙尘": ["红茶", "熟普", "黑茶"],
}


def _city_to_adcode(city: str) -> str | None:
    """城市名 → 高德 adcode"""
    try:
        resp = httpx.get(
            "https://restapi.amap.com/v3/config/district",
            params={"keywords": city, "key": Config.AMAP_API_KEY, "subdistrict": 0},
            timeout=8.0,
        )
        resp.raise_for_status()
        data = resp.json()
        districts = data.get("districts", [])
        if districts and districts[0].get("adcode"):
            return districts[0]["adcode"]
    except Exception as e:
        logger.error(f"城市查询失败: {e}")
    return None


def _get_weather(adcode: str) -> dict | None:
    """adcode → 高德实时天气"""
    try:
        resp = httpx.get(
            "https://restapi.amap.com/v3/weather/weatherInfo",
            params={"city": adcode, "key": Config.AMAP_API_KEY, "extensions": "base"},
            timeout=8.0,
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("status") == "1" and data.get("lives"):
            return data["lives"][0]
    except Exception as e:
        logger.error(f"天气查询失败: {e}")
    return None


@tool
def get_weather_recommendation(city: str = "北京") -> str:
    """获取指定城市的天气信息，并根据天气推荐今日适合的茶类。
    参数:
        city: 城市名称，如'北京'、'上海'、'杭州'
    返回:
        天气信息 + 推荐茶品列表
    """
    logger.info(f"S4 天气推荐: city={city}")

    if not Config.AMAP_API_KEY:
        return "天气服务未配置，请在 .env 中设置 AMAP_API_KEY（高德地图 Key）。"

    adcode = _city_to_adcode(city)
    if not adcode:
        return f"未找到「{city}」的天气数据，请检查城市名称是否正确。"

    live = _get_weather(adcode)
    if not live:
        return "天气服务暂不可用。今日建议尝试红茶或熟普——通用暖身推荐，适合大多数天气。"

    weather_text = live["weather"]
    temp = live["temperature"]
    humidity = live["humidity"]
    wind_dir = live["winddirection"]
    wind_power = live["windpower"]

    recommended: list[str] = []
    for key, teas in WEATHER_TEA_MAP.items():
        if key in weather_text:
            recommended = teas
            break
    if not recommended:
        recommended = ["红茶", "熟普"]

    return (
        f"{city} 今日天气：{weather_text}，{temp}°C，"
        f"湿度 {humidity}%，{wind_dir}{wind_power}级。\n"
        f"推荐茶类：{', '.join(recommended)}。\n"
        f"如需某款茶的具体冲泡参数，请告诉我茶名和器具。"
    )
