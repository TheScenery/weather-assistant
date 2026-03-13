"""
用户穿衣偏好：持久化存储，供穿衣建议时参考并持续优化。
"""
import os
import json

# 与 agent 同目录下的 JSON 文件，可改为按 user_id 分文件
PREFERENCES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "user_preferences.json")
KEY_DRESSING_NOTES = "dressing_notes"


def _load() -> dict:
    if not os.path.exists(PREFERENCES_FILE):
        return {KEY_DRESSING_NOTES: []}
    try:
        with open(PREFERENCES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {KEY_DRESSING_NOTES: []}


def _save(data: dict) -> None:
    with open(PREFERENCES_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_dressing_preferences() -> str:
    """
    返回当前用户穿衣偏好的可读摘要，供模型在给穿衣建议时结合使用。
    """
    data = _load()
    notes = data.get(KEY_DRESSING_NOTES) or []
    if not notes:
        return "暂无记录；用户尚未提供穿衣偏好或反馈。"
    return "；".join(notes)


def add_dressing_preference(description: str) -> str:
    """
    记录一条用户穿衣偏好或反馈（如「怕冷」「上次穿多了」「不喜欢打伞」），
    后续给穿衣建议时会参考这些信息，实现持续提升。
    :param description: 偏好描述，建议简洁清晰
    :return: 确认文案
    """
    description = (description or "").strip()
    if not description:
        return "未收到有效描述，请用一句话说明你的穿衣习惯或反馈。"
    data = _load()
    notes = data.get(KEY_DRESSING_NOTES) or []
    notes.append(description)
    data[KEY_DRESSING_NOTES] = notes
    _save(data)
    return f"已记住：{description}。之后给你穿衣建议时会参考这条偏好。"


def clear_dressing_preferences() -> str:
    """清空已保存的穿衣偏好（可用于用户说「忘掉我的偏好」时）。"""
    _save({KEY_DRESSING_NOTES: []})
    return "已清空所有穿衣偏好记录。"
