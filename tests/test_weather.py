# 本模块负责：get_weather_recommendation 工具函数的单元测试
# S5 茶馆工具（无Key/正常返回/空结果降级）

import pytest
from unittest.mock import patch, MagicMock
from app.tools.weather import get_weather_recommendation


def _mock_district_response():
    """模拟高德行政区划查询返回"""
    resp = MagicMock()
    resp.json.return_value = {"districts": [{"adcode": "110000"}]}
    resp.raise_for_status = MagicMock()
    return resp


def _mock_weather_response(weather_text="晴", temp="25", humidity="45",
                           wind_dir="南", wind_power="2"):
    """模拟高德天气查询返回"""
    resp = MagicMock()
    resp.json.return_value = {
        "status": "1",
        "lives": [{
            "weather": weather_text, "temperature": temp,
            "humidity": humidity, "winddirection": wind_dir,
            "windpower": wind_power,
        }]
    }
    resp.raise_for_status = MagicMock()
    return resp


def test_weather_no_api_key():
    with patch("app.tools.weather.Config") as mock_config:
        mock_config.AMAP_API_KEY = None
        result = get_weather_recommendation.invoke({"city": "北京"})
        assert "未配置" in result


def test_weather_sunny():
    with patch("app.tools.weather.Config") as mock_config:
        mock_config.AMAP_API_KEY = "fake_key"
        with patch("app.tools.weather.httpx.get") as mock_get:
            mock_get.side_effect = [
                _mock_district_response(),
                _mock_weather_response("晴", "28"),
            ]
            result = get_weather_recommendation.invoke({"city": "北京"})
            assert "北京" in result
            assert "28°C" in result
            assert "绿茶" in result or "白茶" in result


def test_weather_rainy():
    with patch("app.tools.weather.Config") as mock_config:
        mock_config.AMAP_API_KEY = "fake_key"
        with patch("app.tools.weather.httpx.get") as mock_get:
            mock_get.side_effect = [
                _mock_district_response(),
                _mock_weather_response("中雨", "15", "93", "东北", "3"),
            ]
            result = get_weather_recommendation.invoke({"city": "上海"})
            assert "红茶" in result or "熟普" in result
            assert "中雨" in result
