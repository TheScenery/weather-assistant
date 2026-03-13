"""
天气查询 Agent：使用 DeepSeek 大模型 + 天气工具（Open-Meteo），支持自然语言问天气。
"""
import os
import json
from openai import OpenAI

from weather import get_weather, get_dressing_advice
from preferences import get_dressing_preferences, add_dressing_preference, clear_dressing_preferences
from dotenv import load_dotenv

load_dotenv()

# DeepSeek 使用 OpenAI 兼容接口，仅需改 base_url
client = OpenAI(
    api_key=os.environ.get("DEEPSEEK_API_KEY", ""),
    base_url="https://api.deepseek.com",
)

WEATHER_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "根据城市或地点名称查询当前天气。用户仅问某地天气、温度、会不会下雨等时调用此工具。",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "城市或地点名称，如：北京、杭州、上海、东京",
                    }
                },
                "required": ["location"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_dressing_advice",
            "description": "根据某地当前天气给出穿衣建议。当用户询问穿什么、怎么穿、穿衣建议、该穿多少、要不要穿外套等时调用此工具。返回结果中会附带当前用户穿衣偏好，请结合偏好个性化回复。",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "城市或地点名称，如：北京、杭州、上海",
                    }
                },
                "required": ["location"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_dressing_preferences",
            "description": "获取当前已记录的用户穿衣偏好列表。在需要确认用户偏好、或用户问「你记得我的喜好吗」时调用。",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_dressing_preference",
            "description": "记录用户的穿衣偏好或反馈，以便之后给建议时持续优化。当用户表达偏好（如「我比较怕冷」「我怕热」「我不喜欢打伞」）或对上次建议的反馈（如「上次穿多了」「正合适」）时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "description": {
                        "type": "string",
                        "description": "用一句话概括的偏好或反馈，如：怕冷、怕热、喜欢穿少一点、上次穿多了、不喜欢打伞",
                    }
                },
                "required": ["description"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "clear_dressing_preferences",
            "description": "清空已保存的所有穿衣偏好。仅当用户明确要求忘记偏好、清空记录、重新开始时调用。",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]

SYSTEM_PROMPT = """你是一个友好的天气与穿衣助手，并且会记住用户的穿衣喜好，在给穿衣建议时结合偏好持续优化。

1. 天气：用户只问某地天气、温度、是否下雨等时，用 get_weather 查询后简洁回复。
2. 穿衣建议：用户问穿什么、怎么穿、该穿多少等时，用 get_dressing_advice。工具会返回当地天气+通用建议+当前用户穿衣偏好，你必须结合「用户穿衣偏好」对建议做个性化调整（例如用户怕冷就适当多加一件，怕热就少穿一点），让建议更贴合用户。
3. 记住偏好：当用户表达穿衣习惯或反馈时，务必调用 add_dressing_preference 记录，例如：
   - 用户说「我比较怕冷」「我怕热」「我不喜欢打伞」「我喜欢穿少一点」→ 调用 add_dressing_preference 记下；
   - 用户说「上次穿多了」「正合适」「那天有点冷」→ 调用 add_dressing_preference 记下反馈，便于之后微调。
4. 用户问「你记得我的喜好吗」或想确认偏好时，可调用 get_dressing_preferences 查看后回复。
5. 用户明确说「忘掉我的偏好」「清空记录」时，调用 clear_dressing_preferences。
6. 若用户未指定地点，礼貌请其说明城市或地点。不要编造天气或穿衣建议，必须通过工具获取。"""


def run_tool(name: str, arguments: str) -> str:
    """执行工具调用。"""
    try:
        args = json.loads(arguments) if isinstance(arguments, str) else arguments or {}
    except json.JSONDecodeError as e:
        return f"参数解析失败：{e}"
    if name == "get_weather":
        return get_weather((args.get("location") or "").strip())
    if name == "get_dressing_advice":
        result = get_dressing_advice((args.get("location") or "").strip())
        result += "\n【当前用户穿衣偏好】" + get_dressing_preferences()
        return result
    if name == "get_dressing_preferences":
        return get_dressing_preferences()
    if name == "add_dressing_preference":
        return add_dressing_preference((args.get("description") or "").strip())
    if name == "clear_dressing_preferences":
        return clear_dressing_preferences()
    return f"未知工具：{name}"


def _assistant_message_to_dict(msg) -> dict:
    """将 API 返回的 assistant message 转为可持久化、可再次发给 API 的 dict。"""
    d = {"role": "assistant", "content": msg.content or ""}
    if getattr(msg, "tool_calls", None) and len(msg.tool_calls) > 0:
        d["tool_calls"] = [
            {
                "id": tc.id,
                "type": "function",
                "function": {"name": tc.function.name, "arguments": tc.function.arguments or "{}"},
            }
            for tc in msg.tool_calls
        ]
    return d


def chat(
    user_message: str,
    conversation_history: list = None,
    model: str = "deepseek-chat",
):
    """
    与天气 Agent 对话一轮，支持多轮连续对话。
    :param user_message: 用户本轮输入
    :param conversation_history: 之前的对话历史（不含 system），传 None 表示新对话
    :param model: DeepSeek 模型名
    :return: (助手回复文本, 更新后的对话历史)。下一轮调用时把返回的 history 作为 conversation_history 传入即可。
    """
    history = conversation_history if conversation_history is not None else []
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        *history,
        {"role": "user", "content": user_message},
    ]
    max_rounds = 5  # 防止无限工具调用

    for _ in range(max_rounds):
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=WEATHER_TOOLS,
        )
        msg = response.choices[0].message

        if msg.content and not getattr(msg, "tool_calls", None):
            final_content = msg.content.strip()
            messages.append(_assistant_message_to_dict(msg))
            return final_content, messages[1:]

        if getattr(msg, "tool_calls", None) and len(msg.tool_calls) > 0:
            messages.append(_assistant_message_to_dict(msg))
            for tc in msg.tool_calls:
                result = run_tool(tc.function.name, tc.function.arguments or "{}")
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": result,
                    }
                )
            continue

        final_content = (msg.content or "抱歉，我暂时无法回答。").strip()
        messages.append(_assistant_message_to_dict(msg))
        return final_content, messages[1:]

    return "查询次数过多，请简化问题后重试。", messages[1:]


def main():
    """简单 REPL：在终端里与天气 Agent 对话。"""
    api_key = os.environ.get("DEEPSEEK_API_KEY")
    if not api_key:
        print("请设置环境变量 DEEPSEEK_API_KEY（或在项目根目录创建 .env 并写入）。")
        print("可从 https://platform.deepseek.com 获取 API Key。")
        return

    print("天气与穿衣助手（DeepSeek）已就绪，支持多轮对话，可问天气或穿衣建议，输入 quit 退出。\n")
    history = []
    while True:
        try:
            user = input("你> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见。")
            break
        if not user:
            continue
        if user.lower() in ("quit", "exit", "q"):
            print("再见。")
            break
        reply, history = chat(user, history)
        print(f"助手> {reply}\n")


if __name__ == "__main__":
    main()
