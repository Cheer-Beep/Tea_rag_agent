# 本模块负责：search_tea_knowledge 工具函数的单元测试
# S1 冲泡工具（正常返回/默认参数/空结果降级）

import pytest
from unittest.mock import patch, MagicMock
from app.tools.knowledge import search_tea_knowledge


@patch("app.tools.knowledge.get_kb_service")
def test_search_knowledge_local_hit(mock_kb_class):
    """验证本地知识库有结果时返回内容"""
    mock_kb = MagicMock()
    mock_kb.hybrid_search.return_value = ["绿茶是不发酵茶，核心工艺为杀青→揉捻→干燥"]
    mock_kb_class.return_value = mock_kb

    result = search_tea_knowledge.invoke({"query": "什么是绿茶", "use_web": False})
    assert "绿茶" in result


@patch("app.tools.knowledge.get_kb_service")
def test_search_knowledge_local_miss_no_web(mock_kb_class):
    """验证本地无结果且不指定 use_web 时返回友好提示"""
    mock_kb = MagicMock()
    mock_kb.hybrid_search.return_value = []
    mock_kb_class.return_value = mock_kb

    result = search_tea_knowledge.invoke({"query": "今天的茶博会", "use_web": False})
    assert isinstance(result, str)
    assert len(result) > 0
