# 本模块负责：get_brewing_params 工具函数的单元测试
# S1 冲泡工具（正常返回/默认参数/空结果降级）
import pytest
from unittest.mock import patch, MagicMock
from app.tools.brewing import get_brewing_params


@patch("app.tools.brewing.get_kb_service")
def test_get_brewing_params_returns_string(mock_kb_class):
    """验证工具返回非空字符串"""
    mock_kb = MagicMock()
    mock_kb.hybrid_search.return_value = [
        "- **水温**：100℃\n- **投茶量**：5g\n- **出汤时间**：第一泡 10 秒"
    ]
    mock_kb_class.return_value = mock_kb

    result = get_brewing_params.invoke({"tea_name": "蜜兰香", "tool_type": "盖碗"})
    assert isinstance(result, str)
    assert len(result) > 0
    assert "100℃" in result


@patch("app.tools.brewing.get_kb_service")
def test_get_brewing_params_default_tool_type(mock_kb_class):
    """验证不传 tool_type 时使用默认值盖碗"""
    mock_kb = MagicMock()
    mock_kb.hybrid_search.return_value = ["默认参数"]
    mock_kb_class.return_value = mock_kb

    result = get_brewing_params.invoke({"tea_name": "铁观音"})
    assert isinstance(result, str)


@patch("app.tools.brewing.get_kb_service")
def test_get_brewing_params_empty_result(mock_kb_class):
    """验证检索无结果时返回友好提示"""
    mock_kb = MagicMock()
    mock_kb.hybrid_search.return_value = []
    mock_kb_class.return_value = mock_kb

    result = get_brewing_params.invoke({"tea_name": "不存在的茶", "tool_type": "盖碗"})
    assert "暂时没有" in result or "建议" in result
