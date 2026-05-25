# 本模块负责：Agent 工具注册，统一管理所有可用工具

from app.tools.brewing import get_brewing_params
from app.tools.knowledge import search_tea_knowledge
from app.tools.weather import get_weather_recommendation
from app.tools.teahouse import search_nearby_teahouses
from app.tools.daily_tea import daily_tea_recommendation
from app.tools.tasting import tasting_guide

ALL_TOOLS = [
    get_brewing_params,
    search_tea_knowledge,
    get_weather_recommendation,
    search_nearby_teahouses,
    daily_tea_recommendation,
    tasting_guide,
]
