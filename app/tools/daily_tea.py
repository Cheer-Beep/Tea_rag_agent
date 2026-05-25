# 本模块负责：每日一茶推荐工具 (S6)，从预设茶品列表中随机推荐一款

import json
import random
from langchain.tools import tool

from app.utils.paths import get_abs_path
from app.utils.logger import get_logger

logger = get_logger(__name__)

_DAILY_TEA_LIST: list[dict] = []
_loaded = False


def _load_daily_tea_data() -> list[dict]:
    """懒加载每日一茶 JSON 数据"""
    global _DAILY_TEA_LIST, _loaded
    if not _loaded:
        path = get_abs_path("data/processed/configs/daily_tea.json")
        with open(path, "r", encoding="utf-8") as f:
            _DAILY_TEA_LIST = json.load(f)
        _loaded = True
    return _DAILY_TEA_LIST


@tool
def daily_tea_recommendation() -> str:
    """随机推荐一款茶，附带冲泡指南和趣味知识。无需参数。"""
    logger.info("S6 每日一茶推荐")
    try:
        teas = _load_daily_tea_data()
        if not teas:
            return "今日茶品推荐列表为空，请联系维护者补充数据。"
        tea = random.choice(teas)
        return (
            f"今日推荐：{tea['name']}\n"
            f"产区：{tea['origin']}\n"
            f"特点：{tea['feature']}\n"
            f"冲泡建议：{tea['brewing']}\n"
            f"趣味知识：{tea['trivia']}"
        )
    except Exception as e:
        logger.error(f"每日一茶推荐失败: {e}")
        return f"每日一茶推荐暂不可用（{e}），请稍后重试。"
