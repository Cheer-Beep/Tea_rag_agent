# 本模块负责：AgentState 定义，LangGraph 状态图的节点间共享状态结构

from typing import TypedDict, Annotated
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """Agent 状态，在 ReAct 循环各节点间流转"""
    messages: Annotated[list, add_messages]  # 对话历史（自动合并）
    user_id: str                              # 用户标识
    slots: dict                               # 提取的槽位 {tea_name, tool_type, location, ...}
    current_scene: str                        # 当前命中的场景 (S1-S8)，空字符串表示未识别
    city: str                                  # 用户所在城市，用于天气/茶馆等城市依赖工具默认值
