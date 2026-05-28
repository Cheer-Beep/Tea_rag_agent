# 本模块负责：ReAct 循环核心，构建 LangGraph StateGraph 实现"思考→行动→观察→再思考"循环

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.base import BaseCheckpointSaver
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool

from app.agent.state import AgentState
from app.utils.logger import get_logger

logger = get_logger(__name__)


def _build_llm_with_tools(llm: BaseChatModel, tools: list[BaseTool]):
    """将工具绑定到 LLM，让 LLM 可以决定调用哪些工具"""
    return llm.bind_tools(tools)


def make_agent_node(llm_with_tools):
    """ReAct 思考节点：LLM 分析当前状态，决定下一步行动"""

    def agent_node(state: AgentState) -> dict:
        logger.info("Agent 进入思考阶段")
        response = llm_with_tools.invoke(state["messages"])
        return {"messages": [response]}

    return agent_node


# 城市依赖工具：LLM 可能省略城市/位置参数，tool_node 自动从 AgentState 注入
_CITY_TOOL_PARAMS: dict[str, str] = {
    "get_weather_recommendation": "city",
    "search_nearby_teahouses": "location",
}


def make_tool_node(tools: list[BaseTool]):
    """ReAct 行动节点：执行 LLM 选择的工具调用"""
    tools_by_name = {tool.name: tool for tool in tools}

    def tool_node(state: AgentState) -> dict:
        last_message = state["messages"][-1]
        tool_calls = getattr(last_message, "tool_calls", None)
        if not tool_calls:
            return {}

        logger.info(f"Agent 执行工具: {[tc['name'] for tc in tool_calls]}")
        messages = []
        for tc in tool_calls:
            tool = tools_by_name.get(tc["name"])
            if tool is None:
                msg = f"未找到工具: {tc['name']}"
                messages.append(ToolMessage(content=msg, tool_call_id=tc["id"]))
                continue
            try:
                args = dict(tc["args"])
                # 城市依赖工具：始终使用 AgentState 的城市覆盖，不依赖 LLM 猜测
                param_name = _CITY_TOOL_PARAMS.get(tc["name"])
                if param_name:
                    state_city = state.get("city", "北京")
                    llm_city = args.get(param_name)
                    if llm_city and llm_city != state_city:
                        logger.info(
                            f"工具 {tc['name']}: LLM 传入 {param_name}={llm_city}，"
                            f"覆盖为 state.city={state_city}"
                        )
                    args[param_name] = state_city
                result = tool.invoke(args)
                messages.append(ToolMessage(content=str(result), tool_call_id=tc["id"]))
            except Exception as e:
                error_msg = f"工具 {tc['name']} 执行失败: {e}"
                logger.error(error_msg)
                messages.append(ToolMessage(content=error_msg, tool_call_id=tc["id"]))
        return {"messages": messages}

    return tool_node


def should_continue(state: AgentState) -> str:
    """决策条件边：LLM 是否还有待执行的工具调用"""
    last_message = state["messages"][-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return END


def build_agent_graph(
    llm: BaseChatModel,
    tools: list[BaseTool],
    checkpointer: BaseCheckpointSaver | None = None,
):
    """
    构建 LangGraph ReAct Agent 状态图

    拓扑:
        agent (思考) ──有工具调用──> tools (行动)
           │                            │
           └── 无工具调用 ──> END <──────┘
    """
    llm_with_tools = _build_llm_with_tools(llm, tools)

    workflow = StateGraph(AgentState)
    workflow.add_node("agent", make_agent_node(llm_with_tools))
    workflow.add_node("tools", make_tool_node(tools))
    workflow.set_entry_point("agent")
    workflow.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    workflow.add_edge("tools", "agent")

    compile_kwargs = {}
    if checkpointer is not None:
        compile_kwargs["checkpointer"] = checkpointer

    return workflow.compile(**compile_kwargs)
