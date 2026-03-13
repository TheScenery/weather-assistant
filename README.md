# 天气查询 Agent

基于 **DeepSeek** 大模型 + **Open-Meteo** 免费天气 API 的天气查询 Agent。用自然语言问某地天气，由模型自动调用天气工具并生成回复。

## 功能

- **天气查询**：自然语言问天气，如「北京今天天气怎么样」「杭州冷不冷」
- **穿衣建议**：问「北京穿什么」「上海明天怎么穿」等，根据当地实时天气给出穿衣与雨具建议
- **记住穿衣喜好**：你说「我比较怕冷」「我怕热」「上次穿多了」等，助手会记住并在之后的建议中结合偏好持续优化；可说「你记得我的喜好吗」查看、或「忘掉我的偏好」清空
- **多轮持续对话**：同一会话内会保留上下文，例如先问「北京穿什么」再问「那上海呢」会理解为问上海的穿衣建议
- 使用 DeepSeek 的 Function Calling，自动选择天气/穿衣/偏好相关工具
- 天气数据来自 Open-Meteo，无需天气 API Key

## 环境要求

- Python 3.8+
- DeepSeek API Key（[平台](https://platform.deepseek.com) 获取）

## 安装

```bash
cd weather-assistant
pip install -r requirements.txt
```

## 配置

复制环境变量示例并填入 DeepSeek API Key：

```bash
cp .env.example .env
# 编辑 .env，设置：
# DEEPSEEK_API_KEY=sk-xxx
```

或在当前 shell 中导出：

```bash
export DEEPSEEK_API_KEY=sk-xxx
```

## 使用

### 交互式对话（REPL）

```bash
python agent.py
```

按提示输入城市或问题，例如：

- 北京天气怎么样
- 上海今天会下雨吗
- 杭州穿什么合适 / 北京怎么穿
- 我比较怕冷（会记住，之后建议会偏暖）
- 你记得我的喜好吗 / 忘掉我的偏好

输入 `quit` 或 `q` 退出。

### 在代码中调用

支持多轮对话：传入并维护 `conversation_history`，每次拿回 `(回复, 新历史)` 供下一轮使用。

```python
from agent import chat

# 单轮（不关心历史）
reply, _ = chat("北京今天天气怎么样")
print(reply)

# 多轮持续对话
history = []
reply, history = chat("北京穿什么合适？", history)
print(reply)
reply, history = chat("那上海呢？", history)  # 助手知道在问上海的穿衣建议
print(reply)
```

## 项目结构

```
weather-assistant/
├── agent.py        # DeepSeek Agent（天气 + 穿衣建议 + 用户偏好记忆）
├── weather.py      # 天气与穿衣建议工具（Open-Meteo）
├── preferences.py  # 用户穿衣偏好持久化（user_preferences.json）
├── requirements.txt
├── .env.example
└── README.md
```

## 说明

- **DeepSeek**：通过 OpenAI 兼容接口（`base_url="https://api.deepseek.com"`）调用，需自行准备 API Key。
- **天气数据**：使用 [Open-Meteo](https://open-meteo.com/) 免费 API，无需注册与 Key，仅供非商业使用。
