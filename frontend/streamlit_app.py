# 本模块负责：Streamlit 聊天界面，提供茶语 TeaWhisper 的对话交互前端

import sys
import os

# 确保项目根目录在 Python 路径中，无论从哪个目录启动
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import uuid

import streamlit as st
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, ToolMessage

from app.agent.startup_check import run_startup_checks
from app.agent.react_loop import build_agent_graph
from app.llm.factory import get_llm
from app.memory.checkpointer import get_checkpointer
from app.tools import ALL_TOOLS
from app.utils.logger import get_logger
from app.utils.prompt_loader import load_system_prompt

logger = get_logger(__name__)

USER_ID = "tea_user_default"

st.set_page_config(
    page_title="茶语 TeaWhisper",
    page_icon="🍵",
    layout="wide",
)

st.title("🍵 茶语 TeaWhisper")
st.caption("你的私人茶道向导 · 会选、会泡、会品")

# Agent
@st.cache_resource
def init_agent():
    llm = get_llm(temperature=0.7)
    checkpointer = get_checkpointer()
    return build_agent_graph(llm, ALL_TOOLS, checkpointer)


agent_graph = init_agent()

# 启动自检
if "startup_checked" not in st.session_state:
    status = run_startup_checks()
    st.session_state.startup_checked = True
    if not status.all_passed:
        st.warning("部分服务未配置，部分功能可能不可用")
        st.text(status.format_report())

# 会话管理
if "chat_id" not in st.session_state:
    st.session_state.chat_id = uuid.uuid4().hex[:8]

if "chats" not in st.session_state:
    st.session_state.chats = {}

# 追踪每个对话是否已注入系统提示词
if "prompt_injected" not in st.session_state:
    st.session_state.prompt_injected = set()

# 侧边栏
with st.sidebar:
    st.subheader("🍵 茶语")

    # 城市设置
    if "user_city" not in st.session_state:
        st.session_state.user_city = "北京"
    st.session_state.user_city = st.text_input("📍 你的城市", value=st.session_state.user_city)

    if st.button("＋ 新对话", key="btn_new_chat", use_container_width=True):
        new_id = uuid.uuid4().hex[:8]
        st.session_state.chat_id = new_id
        st.session_state.messages = []
        st.session_state.chats[new_id] = "新对话"
        st.session_state.prompt_injected.discard(new_id)
        st.rerun()

    if st.session_state.chats:
        st.markdown("---")
        st.caption("历史对话")
        for cid, label in list(st.session_state.chats.items()):
            if st.button(f"💬 {label}", key=f"chat_{cid}", use_container_width=True):
                st.session_state.chat_id = cid
                st.session_state.messages = []
                config = {"configurable": {"thread_id": f"{USER_ID}_{cid}"}}
                try:
                    state = agent_graph.get_state(config)
                    if state and state.values:
                        for msg in state.values.get("messages", []):
                            if isinstance(msg, HumanMessage):
                                st.session_state.messages.append({"role": "user", "content": msg.content})
                            elif isinstance(msg, AIMessage):
                                st.session_state.messages.append({"role": "assistant", "content": msg.content})
                except Exception:
                    pass
                st.rerun()

# 恢复当前对话历史
if "messages" not in st.session_state:
    st.session_state.messages = []
    try:
        config = {"configurable": {"thread_id": f"{USER_ID}_{st.session_state.chat_id}"}}
        state = agent_graph.get_state(config)
        if state and state.values:
            for msg in state.values.get("messages", []):
                if isinstance(msg, HumanMessage):
                    st.session_state.messages.append({"role": "user", "content": msg.content})
                elif isinstance(msg, AIMessage):
                    st.session_state.messages.append({"role": "assistant", "content": msg.content})
    except Exception:
        pass

# 快捷入口
col1, col2, col3, col4, col5 = st.columns(5)
with col1:
    if st.button("🫖 我想泡茶", key="btn_brew", use_container_width=True):
        st.session_state.pending_input = "我想泡茶"
with col2:
    if st.button("🌤 今天喝什么", key="btn_weather", use_container_width=True):
        st.session_state.pending_input = "今天适合喝什么茶"
with col3:
    if st.button("📖 茶知识", key="btn_knowledge", use_container_width=True):
        st.session_state.pending_input = "介绍一下六大茶类"
with col4:
    if st.button("📍 附近茶馆", key="btn_teahouse", use_container_width=True):
        st.session_state.pending_input = "附近有什么茶馆"
with col5:
    if st.button("🎲 每日一茶", key="btn_daily", use_container_width=True):
        st.session_state.pending_input = "来一杯每日一茶"

# 渲染消息
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# 处理输入 -- chat_input 必须始终渲染，否则快捷按钮触发后输入框永久消失
chat_input_value = st.chat_input("今天想喝点什么？")
user_input = None
if "pending_input" in st.session_state and st.session_state.pending_input:
    user_input = st.session_state.pending_input
    st.session_state.pending_input = None
elif chat_input_value:
    user_input = chat_input_value

if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    config = {"configurable": {"thread_id": f"{USER_ID}_{st.session_state.chat_id}"}}

    with st.chat_message("assistant"):
        with st.spinner("思考中..."):
            try:
                # 每个新对话首次发送时注入系统提示词
                msgs = [HumanMessage(content=user_input)]
                cid = st.session_state.chat_id
                if cid not in st.session_state.prompt_injected:
                    system_prompt = load_system_prompt()
                    # 注入用户城市，天气/茶馆工具默认使用此城市
                    city_hint = (
                        f"\n\n[系统提示] 当前用户的所在城市是：{st.session_state.user_city}。"
                        f"当用户询问天气或附近茶馆但未明确指定城市时，请默认使用此城市。"
                    )
                    msgs.insert(0, SystemMessage(content=system_prompt + city_hint))
                    st.session_state.prompt_injected.add(cid)

                inputs = {
                    "messages": msgs,
                    "user_id": USER_ID,
                    "slots": {},
                    "current_scene": "",
                }
                result = agent_graph.invoke(inputs, config)
                last_msg = result["messages"][-1]
                response_content = last_msg.content if hasattr(last_msg, "content") else str(last_msg)
                st.markdown(response_content)

                st.session_state.messages.append(
                    {"role": "assistant", "content": response_content}
                )

                if st.session_state.chats.get(st.session_state.chat_id) == "新对话":
                    st.session_state.chats[st.session_state.chat_id] = user_input[:20]
            except Exception as e:
                error_msg = f"抱歉，出了点问题：{e}"
                st.error(error_msg)
                logger.error(f"Agent 调用失败: {e}")
                st.session_state.messages.append(
                    {"role": "assistant", "content": error_msg}
                )
