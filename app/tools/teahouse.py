# 本模块负责：茶馆搜索工具 (S5)，通过高德地图 API 搜索附近茶馆和茶叶店

import httpx
from langchain.tools import tool

from app.utils.config import Config
from app.utils.logger import get_logger

logger = get_logger(__name__)


@tool
def search_nearby_teahouses(location: str) -> str:
    """搜索指定位置附近的茶馆和茶叶店。
    参数:
        location: 位置描述，可以是城市名（如'北京'）、地址或经纬度（'116.4,39.9'）
    返回:
        茶馆/茶叶店列表（名称、地址、距离）
    """
    logger.info(f"S5 茶馆搜索: location={location}")

    if not Config.AMAP_API_KEY:
        return "高德地图服务未配置，请在 .env 中设置 AMAP_API_KEY。"

    try:
        resp = httpx.get(
            "https://restapi.amap.com/v3/place/text",
            params={
                "key": Config.AMAP_API_KEY,
                "keywords": "茶馆|茶叶店",
                "city": location,
                "offset": 5,
            },
            timeout=10.0,
        )
        resp.raise_for_status()
        data = resp.json()
    except httpx.TimeoutException:
        logger.error("高德 API 请求超时")
        return "茶馆搜索请求超时，请稍后重试。"
    except Exception as e:
        logger.error(f"高德 API 请求失败: {e}")
        return f"茶馆搜索暂不可用（{e}）。请稍后重试或尝试其他城市。"

    pois = data.get("pois", [])
    if not pois:
        return f"在「{location}」附近未找到茶馆或茶叶店，请尝试搜索其他区域。"

    lines = [f"「{location}」附近的茶馆/茶叶店："]
    for i, p in enumerate(pois[:5], 1):
        name = p.get("name", "未知")
        addr = p.get("address", "地址未知")
        dist = p.get("distance", "?")
        dist_str = f"{dist}m" if dist != "?" else "距离未知"
        lines.append(f"{i}. {name} | {addr} | {dist_str}")

    return "\n".join(lines)
