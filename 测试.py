import os
import requests
from dotenv import load_dotenv, find_dotenv

# 自动寻找并加载当前目录或上级目录中的 .env 文件
load_dotenv(find_dotenv())

def call_qianwen_api(prompt: str) -> str:
    api_key = os.getenv("QIANWEN_API_KEY")
    if not api_key:
        raise ValueError("请先在 .env 中设置 QIANWEN_API_KEY")

    endpoint = os.getenv("QIANWEN_API_URL", "https://api.qianwen.com/v1/chat/completions")
    model = os.getenv("QIANWEN_MODEL", "qianwen-1.0")

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    payload = {
        "model": model,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7,
        "max_tokens": 1024,
    }

    response = requests.post(endpoint, json=payload, headers=headers, timeout=30)
    response.raise_for_status()
    data = response.json()
    return data["choices"][0]["message"]["content"]

if __name__ == "__main__":
    user_prompt = "你好，请给我写一段调用千问 API 的 Python 代码示例。"
    result = call_qianwen_api(user_prompt)
    print("千问返回：")
    print(result)