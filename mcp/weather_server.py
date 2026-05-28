from typing import Any
import httpx
import time
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("weather-cn", log_level="ERROR")

# ========== 配置 ==========
# 中国气象局官方 API（完全免费，无需 API Key）
CMA_API_BASE = "http://weather.cma.cn/api"


async def make_cma_request(url: str) -> dict[str, Any] | None:
    """向中国气象局 API 发起请求。"""
    headers = {
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, headers=headers, timeout=30.0)
            response.raise_for_status()
            response.encoding = "gbk"
            data = response.json()
            # 中国气象局 API 使用 code 0 表示成功
            if data.get("code") != 0:
                return {
                    "_error": True,
                    "_error_code": data.get("code"),
                    "_error_msg": data.get("msg"),
                }
            return data
        except Exception as e:
            return {
                "_error": True,
                "_error_code": str(type(e).__name__),
                "_error_msg": str(e),
            }


async def search_station(city_name: str) -> tuple[str, str] | None:
    """搜索城市对应的监测站 ID。

    返回: (station_id, station_name) 或 None
    """
    timestamp = int(time.time() * 1000)
    url = f"{CMA_API_BASE}/autocomplete?q={city_name}&limit=5&timestamp={timestamp}"
    data = await make_cma_request(url)

    if not data or data.get("_error"):
        return None

    stations = data.get("data", [])
    if not stations:
        return None

    # 返回第一个匹配的监测站
    # 格式: "监测站ID|中文名|英文名|国家"
    first = stations[0]
    parts = first.split("|")
    if len(parts) >= 2:
        return parts[0], parts[1]
    return None


def format_now_weather(data: dict) -> str:
    """将实时天气数据格式化为可读字符串。"""
    location = data.get("location", {})
    now = data.get("now", {})

    return f"""
📍 实时天气 - {location.get("name", "未知")}
位置: {location.get("path", "未知")}
温度: {now.get("temperature", "--")}°C
体感温度: {now.get("feelst", "--")}°C
风向: {now.get("windDirection", "未知")}
风速: {now.get("windSpeed", "--")} m/s
风力: {now.get("windScale", "--")}
湿度: {now.get("humidity", "--")}%
气压: {now.get("pressure", "--")} hPa
降水量: {now.get("precipitation", "0")} mm
更新时间: {data.get("lastUpdate", "未知")}
"""


def format_forecast(data: dict) -> str:
    """将天气预报数据格式化为可读字符串。"""
    location = data.get("location", {})
    daily_list = data.get("daily", [])

    if not daily_list:
        return "暂无预报数据。"

    result = f"📍 天气预报 - {location.get('name', '未知')}\n位置: {location.get('path', '未知')}\n"

    for day in daily_list:
        result += f"""
📅 {day.get("date", "未知日期")}
  白天: {day.get("dayText", "未知")} / 夜间: {day.get("nightText", "未知")}
  温度: {day.get("low", "--")}°C ~ {day.get("high", "--")}°C
  风向: 白天 {day.get("dayWindDirection", "未知")} {day.get("dayWindScale", "--")} / 夜间 {day.get("nightWindDirection", "未知")} {day.get("nightWindScale", "--")}
"""

    result += f"\n更新时间: {data.get('lastUpdate', '未知')}"
    return result


@mcp.tool()
async def get_weather_now(city: str) -> str:
    """获取指定城市的实时天气（中国气象局数据）。

    Args:
        city: 城市名称（如"北京"、"沈阳"、"上海"）
    """
    # 先搜索监测站 ID
    station = await search_station(city)
    if not station:
        return f"未找到城市「{city}」的监测站，请检查城市名称是否正确。"

    station_id, station_name = station

    # 获取实时天气
    url = f"{CMA_API_BASE}/now/{station_id}"
    data = await make_cma_request(url)

    if not data:
        return "网络请求失败。"

    if data.get("_error"):
        return f"API 返回错误: {data.get('_error_msg', '未知错误')}"

    return format_now_weather(data.get("data", {}))


@mcp.tool()
async def get_weather_forecast(city: str, days: int = 3) -> str:
    """获取指定城市的天气预报（中国气象局数据）。

    Args:
        city: 城市名称（如"北京"、"沈阳"、"上海"）
        days: 预报天数（最多7天，默认3天）
    """
    # 先搜索监测站 ID
    station = await search_station(city)
    if not station:
        return f"未找到城市「{city}」的监测站，请检查城市名称是否正确。"

    station_id, station_name = station

    # 获取天气预报
    url = f"{CMA_API_BASE}/weather/{station_id}"
    data = await make_cma_request(url)

    if not data:
        return "网络请求失败。"

    if data.get("_error"):
        return f"API 返回错误: {data.get('_error_msg', '未知错误')}"

    weather_data = data.get("data", {})
    daily_list = weather_data.get("daily", [])

    # 截取指定天数
    if daily_list and days > 0:
        weather_data["daily"] = daily_list[: min(days, 7)]

    return format_forecast(weather_data)


if __name__ == "__main__":
    mcp.run(transport="stdio")
