# 本模块负责：search_nearby_teahouses 工具函数的单元测试
# S4 天气工具（无Key/晴天/雨天推荐）

import pytest
from unittest.mock import patch, MagicMock
from app.tools.teahouse import search_nearby_teahouses


def test_teahouse_no_api_key():
    """验证未配置 API Key 时返回提示"""
    with patch("app.tools.teahouse.Config") as mock_config:
        mock_config.AMAP_API_KEY = None
        result = search_nearby_teahouses.invoke({"location": "北京"})
        assert "未配置" in result


def test_teahouse_with_results():
    """验证正常返回茶馆列表"""
    with patch("app.tools.teahouse.Config") as mock_config:
        mock_config.AMAP_API_KEY = "fake_key"
        with patch("app.tools.teahouse.httpx.get") as mock_get:
            mock_resp = MagicMock()
            mock_resp.json.return_value = {
                "pois": [
                    {"name": "老舍茶馆", "address": "前门西大街", "distance": "500"},
                    {"name": "吴裕泰茶庄", "address": "东四北大街", "distance": "1200"},
                ]
            }
            mock_resp.raise_for_status = MagicMock()
            mock_get.return_value = mock_resp
            result = search_nearby_teahouses.invoke({"location": "北京"})
            assert "老舍茶馆" in result
            assert "吴裕泰" in result


def test_teahouse_empty_results():
    """验证无结果时返回友好提示"""
    with patch("app.tools.teahouse.Config") as mock_config:
        mock_config.AMAP_API_KEY = "fake_key"
        with patch("app.tools.teahouse.httpx.get") as mock_get:
            mock_resp = MagicMock()
            mock_resp.json.return_value = {"pois": []}
            mock_resp.raise_for_status = MagicMock()
            mock_get.return_value = mock_resp
            result = search_nearby_teahouses.invoke({"location": "火星"})
            assert "未找到" in result or "尝试" in result
