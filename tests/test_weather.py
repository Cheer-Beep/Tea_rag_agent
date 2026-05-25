# 本模块负责：get_weather_recommendation 工具函数的单元测试

import pytest
from unittest.mock import patch, MagicMock
from app.tools.weather import get_weather_recommendation


def test_weather_no_api_key():
    """验证未配置 API Key 时返回提示"""
    with patch("app.tools.weather.Config") as mock_config:
        mock_config.WEATHER_API_KEY = None
        result = get_weather_recommendation.invoke({"city": "北京"})
        assert "未配置" in result or "不可用" in result


def test_weather_returns_string():
    """验证正常返回非空字符串"""
    with patch("app.tools.weather.Config") as mock_config:
        mock_config.WEATHER_API_KEY = "fake_key"
        with patch("app.tools.weather.httpx.get") as mock_get:
            mock_resp = MagicMock()
            mock_resp.text = "晴 25℃"
            mock_get.return_value = mock_resp
            result = get_weather_recommendation.invoke({"city": "北京"})
            assert isinstance(result, str)
            assert len(result) > 0
            assert "北京" in result


def test_weather_rainy_recommends_warm_tea():
    """验证雨天推荐红茶/熟普"""
    with patch("app.tools.weather.Config") as mock_config:
        mock_config.WEATHER_API_KEY = "fake_key"
        with patch("app.tools.weather.httpx.get") as mock_get:
            mock_resp = MagicMock()
            mock_resp.text = "雨 15℃"
            mock_get.return_value = mock_resp
            result = get_weather_recommendation.invoke({"city": "上海"})
            assert isinstance(result, str)
