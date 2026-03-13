"""
天气查询工具：通过 Open-Meteo 免费 API 获取实时天气（无需 API Key）。
"""
import requests

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


def _fetch_weather_data(location: str):
    """
    根据城市名获取原始天气数据。
    :return: (location_name, current_dict) 或 (None, error_string)
    """
    location = (location or "").strip()
    if not location:
        return None, "错误：请提供要查询的城市或地点名称。"

    try:
        geo = requests.get(
            GEOCODE_URL,
            params={"name": location, "count": 1, "language": "zh"},
            timeout=10,
        )
        geo.raise_for_status()
        data = geo.json()
    except requests.RequestException as e:
        return None, f"获取地点信息失败：{e}"
    except Exception as e:
        return None, f"解析地点失败：{e}"

    results = data.get("results")
    if not results:
        return None, f"未找到与「{location}」匹配的地点，请换一个名称试试。"

    first = results[0]
    lat, lon = first["latitude"], first["longitude"]
    name = first.get("name", location)
    tz = first.get("timezone", "auto")

    try:
        weather = requests.get(
            FORECAST_URL,
            params={
                "latitude": lat,
                "longitude": lon,
                "current": [
                    "temperature_2m",
                    "relative_humidity_2m",
                    "weather_code",
                    "wind_speed_10m",
                    "wind_direction_10m",
                    "precipitation",
                ],
                "timezone": tz,
            },
            timeout=10,
        )
        weather.raise_for_status()
        w = weather.json()
    except requests.RequestException as e:
        return None, f"获取天气失败：{e}"
    except Exception as e:
        return None, f"解析天气失败：{e}"

    current = w.get("current", {})
    current["_location_name"] = name
    return name, current


def get_weather(location: str) -> str:
    """
    根据城市或地点名称查询当前天气。
    :param location: 城市名或地点，如 "北京"、"杭州"、"San Francisco"
    :return: 天气描述字符串，失败时返回错误信息
    """
    name, current = _fetch_weather_data(location)
    if name is None:
        return current  # current 为错误信息

    temp = current.get("temperature_2m")
    humidity = current.get("relative_humidity_2m")
    code = current.get("weather_code", 0)
    wind_speed = current.get("wind_speed_10m")
    wind_dir = current.get("wind_direction_10m")
    precip = current.get("precipitation")
    desc = _weather_code_to_desc(code)

    parts = [
        f"地点：{name}",
        f"天气：{desc}",
        f"温度：{temp}°C" if temp is not None else None,
        f"湿度：{humidity}%" if humidity is not None else None,
        f"风速：{wind_speed} km/h，风向 {wind_dir}°" if wind_speed is not None else None,
        f"降水：{precip} mm" if precip is not None and float(precip or 0) > 0 else None,
    ]
    return "；".join(p for p in parts if p)


def get_dressing_advice(location: str) -> str:
    """
    根据城市或地点查询当前天气，并给出穿衣建议。
    :param location: 城市名或地点
    :return: 天气摘要 + 穿衣建议，失败时返回错误信息
    """
    name, current = _fetch_weather_data(location)
    if name is None:
        return current

    temp = current.get("temperature_2m")
    code = int(current.get("weather_code", 0))
    wind_speed = current.get("wind_speed_10m") or 0
    precip = float(current.get("precipitation") or 0)
    desc = _weather_code_to_desc(code)

    weather_summary = f"地点：{name}；天气：{desc}；温度：{temp}°C"
    advice = _dressing_advice(temp=temp, weather_code=code, wind_speed=wind_speed, precipitation=precip)
    return f"{weather_summary}\n穿衣建议：{advice}"


def _dressing_advice(
    temp,
    weather_code: int,
    wind_speed: float,
    precipitation: float,
) -> str:
    """根据温度、天气现象、风速、降水给出穿衣建议。"""
    if temp is None:
        return "暂无温度数据，请根据体感适当增减衣物。"
    t = float(temp)
    tips = []

    # 按温度分层
    if t >= 30:
        tips.append("短袖、短裤或薄长裤，戴帽子、墨镜，注意防晒防暑，多补水。")
    elif t >= 25:
        tips.append("短袖 + 薄长裤或短裤即可，可备薄外套在空调房穿。")
    elif t >= 20:
        tips.append("长袖 T 恤或薄衬衫，早晚可加薄外套。")
    elif t >= 15:
        tips.append("长袖 + 薄外套或针织衫，早晚偏凉注意保暖。")
    elif t >= 10:
        tips.append("外套、毛衣或卫衣，建议穿长裤。")
    elif t >= 0:
        tips.append("厚外套、毛衣、秋裤，围巾手套视体感佩戴。")
    else:
        tips.append("羽绒服或厚大衣、毛衣、秋裤、帽子手套，注意防冻。")

    # 降水 / 雨雪
    rain_codes = {51, 53, 55, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99}
    snow_codes = {71, 73, 75, 77, 85, 86}
    if code in rain_codes or precipitation > 0:
        tips.append("有雨，请带雨具、穿防水的鞋或外套。")
    if code in snow_codes:
        tips.append("有雪，注意防滑保暖，穿防滑鞋。")

    # 风大
    if wind_speed and float(wind_speed) >= 20:
        tips.append("风力较大，建议穿防风外套，避免穿过于宽松易吹起的衣物。")

    return " ".join(tips)


def _weather_code_to_desc(code: int) -> str:
    """WMO 天气代码转简短中文描述。"""
    # https://open-meteo.com/en/docs#api_form 中的 Weather code 表
    table = {
        0: "晴",
        1: "大部晴朗",
        2: "局部多云",
        3: "多云",
        45: "雾",
        48: "雾凇",
        51: "毛毛雨（轻）",
        53: "毛毛雨（中）",
        55: "毛毛雨（密）",
        61: "小雨",
        63: "中雨",
        65: "大雨",
        66: "冻雨（轻）",
        67: "冻雨（重）",
        71: "小雪",
        73: "中雪",
        75: "大雪",
        77: "雪粒",
        80: "小阵雨",
        81: "中阵雨",
        82: "大阵雨",
        85: "小阵雪",
        86: "大阵雪",
        95: "雷暴",
        96: "雷暴伴小冰雹",
        99: "雷暴伴大冰雹",
    }
    return table.get(int(code), "未知")
