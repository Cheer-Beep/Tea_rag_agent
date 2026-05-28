# 本模块负责：FastAPI 入口，封装 Agent 为 REST API 供 HTML 前端调用

import asyncio
import threading
import sqlite3
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.agent.react_loop import build_agent_graph
from app.llm.factory import get_llm
from app.memory.checkpointer import get_checkpointer
from app.tools import ALL_TOOLS
from app.utils.config import Config
from app.utils.logger import get_logger
from app.utils.prompt_loader import load_system_prompt

logger = get_logger(__name__)

app = FastAPI(title="茶语 TeaWhisper API", version="1.0.0")

# CORS 域名通过环境变量配置，生产部署时设为具体前端域名
app.add_middleware(
    CORSMiddleware,
    allow_origins=Config.CORS_ORIGINS.split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    user_id: str
    message: str
    session_id: str = "default"
    city: str = "北京"


class ChatResponse(BaseModel):
    response: str
    scene: str = ""


# ── Agent 全局单例（双重检查锁定，线程安全） ──────────
# LangGraph StateGraph 按 thread_id 隔离状态，多线程并发 invoke 各自独立
# SqliteSaver 采用 WAL 模式，支持并发读 + 单写者串行化
_agent_graph = None
_checkpointer = None
_agent_lock = threading.Lock()
_checkpointer_lock = threading.Lock()


def _ensure_checkpointer():
    """确保 checkpointer 已初始化（双重检查锁定，与 Agent Graph 解耦）"""
    global _checkpointer
    if _checkpointer is None:
        with _checkpointer_lock:
            if _checkpointer is None:
                _checkpointer = get_checkpointer()


def _build_agent():
    """构建 Agent Graph（需要 LLM 初始化，开销较高）"""
    _ensure_checkpointer()
    llm = get_llm(temperature=0.7)
    return build_agent_graph(llm, ALL_TOOLS, _checkpointer)


def _lazy_init_agent():
    """线程安全的懒初始化"""
    global _agent_graph, _checkpointer
    if _agent_graph is None:
        with _agent_lock:
            if _agent_graph is None:
                _agent_graph = _build_agent()
    return _agent_graph


# 线程池：将同步的 agent_graph.invoke() 扔到线程池执行，避免阻塞 uvicorn 事件循环
_executor = ThreadPoolExecutor(max_workers=4)


@app.on_event("shutdown")
def _shutdown_executor():
    _executor.shutdown(wait=True)


# ── API 端点 ─────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    from langchain_core.messages import HumanMessage, SystemMessage

    logger.info(f"收到用户 {req.user_id} 消息: {req.message[:50]}...")

    config = {"configurable": {"thread_id": f"{req.user_id}_{req.session_id}", "checkpoint_ns": ""}}
    msgs = [HumanMessage(content=req.message)]

    # 新会话首次消息时注入系统提示词
    _ensure_checkpointer()
    try:
        state = _lazy_init_agent().get_state(config)
        existing_messages = state.values.get("messages", []) if state and state.values else []
        if not existing_messages:
            city_hint = f"\n\n[系统提示] 当前用户的所在城市是：{req.city}。当用户询问天气或附近茶馆但未明确指定城市时，请默认使用此城市。"
            msgs.insert(0, SystemMessage(content=load_system_prompt() + city_hint))
    except KeyError:
        # 首次对话，checkpointer 中无记录
        city_hint = f"\n\n[系统提示] 当前用户的所在城市是：{req.city}。当用户询问天气或附近茶馆但未明确指定城市时，请默认使用此城市。"
        msgs.insert(0, SystemMessage(content=load_system_prompt() + city_hint))
    except Exception as e:
        # checkpointer 真实错误：记录但不阻塞对话
        logger.error(f"Checkpointer 读取失败: {e}")
        msgs.insert(0, SystemMessage(content=load_system_prompt()))

    inputs = {
        "messages": msgs,
        "user_id": req.user_id,
        "slots": {},
        "current_scene": "",
        "city": req.city,
    }

    try:
        agent_graph = _lazy_init_agent()
        loop = asyncio.get_running_loop()
        result = await loop.run_in_executor(_executor, agent_graph.invoke, inputs, config)
        last_msg = result["messages"][-1]
        response_content = last_msg.content if hasattr(last_msg, "content") else str(last_msg)
        scene = result.get("current_scene", "")
        return ChatResponse(response=response_content, scene=scene)
    except Exception as e:
        logger.error(f"Agent 调用失败: {e}")
        raise HTTPException(status_code=500, detail=f"Agent 调用失败: {e}")


@app.get("/chat/{user_id}/{session_id}")
async def get_chat_messages(user_id: str, session_id: str):
    """获取指定会话的消息历史（用于切换对话时恢复消息）"""
    _ensure_checkpointer()
    config = {"configurable": {"thread_id": f"{user_id}_{session_id}", "checkpoint_ns": ""}}
    try:
        state = _lazy_init_agent().get_state(config)
        messages = []
        if state and state.values and state.values.get("messages"):
            from langchain_core.messages import HumanMessage, AIMessage
            for msg in state.values["messages"]:
                if isinstance(msg, HumanMessage):
                    messages.append({"role": "user", "content": msg.content})
                elif isinstance(msg, AIMessage):
                    messages.append({"role": "assistant", "content": msg.content})
        return {"messages": messages}
    except Exception as e:
        logger.error(f"获取会话消息失败: {e}")
        return {"messages": []}


@app.get("/history/{user_id}")
async def get_history(user_id: str, limit: int = 10, offset: int = 0):
    """获取用户对话历史摘要"""
    logger.info(f"获取历史: user={user_id}")
    try:
        with sqlite3.connect(Config.CHECKPOINTER_DB_PATH) as conn:
            cur = conn.cursor()
            prefix = f"{user_id}_"
            cur.execute(
                "SELECT DISTINCT thread_id FROM checkpoints WHERE thread_id LIKE ? ORDER BY thread_id DESC LIMIT ? OFFSET ?",
                (f"{prefix}%", limit, offset),
            )
            rows = cur.fetchall()

        # 确保 checkpointer 已初始化（/history 可能先于 /chat 被调用，但无需加载 LLM）
        _ensure_checkpointer()

        sessions = []
        for (thread_id,) in rows:
            sid = thread_id.replace(prefix, "", 1)
            cfg = {"configurable": {"thread_id": thread_id, "checkpoint_ns": ""}}
            state = _lazy_init_agent().get_state(cfg)
            summary = "空对话"
            if state and state.values and state.values.get("messages"):
                for msg in state.values["messages"]:
                    if hasattr(msg, "content") and msg.content and not msg.__class__.__name__ == "SystemMessage":
                        summary = msg.content[:50]
                        break
            sessions.append({"session_id": sid, "summary": summary})

        return {"sessions": sessions, "total": len(sessions)}
    except Exception as e:
        logger.error(f"获取历史失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取历史失败: {e}")


@app.get("/notes/{user_id}")
async def get_notes(user_id: str, limit: int = 10, tea_name: str = ""):
    """获取用户品鉴笔记列表"""
    logger.info(f"获取笔记: user={user_id}, tea={tea_name}")
    try:
        from chromadb import PersistentClient

        client = PersistentClient(path=Config.CHROMA_PERSIST_DIR)
        collection = client.get_or_create_collection("tasting_notes")
        result = collection.get(limit=limit)
        notes = []
        if result and result.get("documents"):
            for i, doc in enumerate(result["documents"]):
                meta = result["metadatas"][i] if result.get("metadatas") else {}
                if tea_name and meta.get("tea_name", "") != tea_name:
                    continue
                notes.append({
                    "id": result["ids"][i],
                    "content": doc,
                    "tea_name": meta.get("tea_name", ""),
                    "date": meta.get("date", ""),
                })
        return {"notes": notes, "total": len(notes)}
    except Exception as e:
        logger.error(f"获取笔记失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取笔记失败: {e}")


@app.delete("/history/{user_id}/{session_id}")
async def delete_history(user_id: str, session_id: str):
    """删除指定会话的对话历史"""
    logger.info(f"删除历史: user={user_id}, session={session_id}")
    try:
        with sqlite3.connect(Config.CHECKPOINTER_DB_PATH) as conn:
            cur = conn.cursor()
            thread_id = f"{user_id}_{session_id}"
            cur.execute("DELETE FROM checkpoints WHERE thread_id = ?", (thread_id,))
            deleted = cur.rowcount
            conn.commit()
        if deleted == 0:
            raise HTTPException(status_code=404, detail="会话不存在")
        return {"deleted": True, "count": deleted}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除历史失败: {e}")
        raise HTTPException(status_code=500, detail=f"删除历史失败: {e}")


@app.delete("/history/{user_id}")
async def delete_all_history(user_id: str):
    """删除该用户全部对话历史"""
    logger.info(f"清空全部历史: user={user_id}")
    try:
        with sqlite3.connect(Config.CHECKPOINTER_DB_PATH) as conn:
            cur = conn.cursor()
            cur.execute(
                "DELETE FROM checkpoints WHERE thread_id LIKE ?",
                (f"{user_id}_%",),
            )
            deleted = cur.rowcount
            conn.commit()
        return {"deleted": True, "count": deleted}
    except Exception as e:
        logger.error(f"清空历史失败: {e}")
        raise HTTPException(status_code=500, detail=f"清空历史失败: {e}")


@app.delete("/notes/{user_id}/{note_id}")
async def delete_note(user_id: str, note_id: str):
    """删除指定品鉴笔记"""
    logger.info(f"删除笔记: user={user_id}, note_id={note_id}")
    try:
        from chromadb import PersistentClient

        client = PersistentClient(path=Config.CHROMA_PERSIST_DIR)
        collection = client.get_or_create_collection("tasting_notes")
        collection.delete(ids=[note_id])
        return {"deleted": True}
    except Exception as e:
        logger.error(f"删除笔记失败: {e}")
        raise HTTPException(status_code=500, detail=f"删除笔记失败: {e}")


# ── 静态文件托管（放最后，避免覆盖 API 路由） ─────────
import os

_frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.isdir(_frontend_path):
    app.mount("/static", StaticFiles(directory=_frontend_path), name="static")
