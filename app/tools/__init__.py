# 本模块负责：Agent 工具注册，统一管理所有可用工具

from app.tools.brewing import get_brewing_params
from app.tools.knowledge import search_tea_knowledge

ALL_TOOLS = [
    get_brewing_params,
    search_tea_knowledge,
]
