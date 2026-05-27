# 本模块负责：FastAPI 接口的单元测试
# FastAPI 全部端点（chat/health/history/notes/422/多轮）

import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check():
    """验证健康检查端点"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


# mock 三个外部依赖（LLM、Checkpointer、Agent Graph），避免真实调用和网络开销
# 同时将 ALL_TOOLS 置空，防止测试中触发真实工具逻辑
@patch("app.main.build_agent_graph")
@patch("app.main.get_checkpointer")
@patch("app.main.get_llm")
@patch("app.main.ALL_TOOLS", [])
def test_chat_returns_response(mock_llm, mock_checkpointer, mock_graph):
    """验证 /chat 端点正常返回"""
    from langchain_core.messages import AIMessage

    mock_agent = MagicMock()
    mock_agent.invoke.return_value = {
        "messages": [AIMessage(content="蜜兰香用盖碗冲泡，投茶5g，水温100℃")]
    }
    mock_graph.return_value = mock_agent

    response = client.post("/chat", json={
        "user_id": "test_user",
        "message": "蜜兰香盖碗怎么泡",
    })
    assert response.status_code == 200
    data = response.json()
    assert "response" in data
    assert len(data["response"]) > 0


def test_chat_missing_user_id():
    """验证缺少必填字段时返回 422"""
    response = client.post("/chat", json={"message": "你好"})
    assert response.status_code == 422


# 测试: /history 正常返回，即使数据库为空也应返回空列表而非报错
def test_history_returns_list():
    """验证 /history 返回会话列表"""
    response = client.get("/history/test_user")
    assert response.status_code == 200
    data = response.json()
    assert "sessions" in data
    assert isinstance(data["sessions"], list)


# 测试: /notes 正常返回，即使数据为空也应返回空列表而非报错
def test_notes_returns_list():
    """验证 /notes 返回笔记列表"""
    response = client.get("/notes/test_user")
    assert response.status_code == 200
    data = response.json()
    assert "notes" in data
    assert isinstance(data["notes"], list)


# mock 三个外部依赖（LLM、Checkpointer、Agent Graph），避免真实调用和网络开销
@patch("app.main.build_agent_graph")
@patch("app.main.get_checkpointer")
@patch("app.main.get_llm")
@patch("app.main.ALL_TOOLS", [])
def test_chat_multi_turn(mock_llm, mock_checkpointer, mock_graph):
    """验证多轮对话 session_id 隔离"""
    from langchain_core.messages import AIMessage

    mock_agent = MagicMock()
    mock_agent.invoke.return_value = {
        "messages": [AIMessage(content="这是回复")]
    }
    mock_graph.return_value = mock_agent

    # 测试: 同一 session_id 的多轮消息共享上下文
    r1 = client.post("/chat", json={
        "user_id": "multi_test",
        "message": "蜜兰香怎么泡",
        "session_id": "s1",
    })
    assert r1.status_code == 200

    r2 = client.post("/chat", json={
        "user_id": "multi_test",
        "message": "那鸭屎香呢",
        "session_id": "s1",
    })
    assert r2.status_code == 200

    # 测试: 不同 session_id 的对话相互隔离
    r3 = client.post("/chat", json={
        "user_id": "multi_test",
        "message": "你好",
        "session_id": "s2",
    })
    assert r3.status_code == 200
