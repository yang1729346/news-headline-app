# test_api.py  放在 app.py 同级目录运行
import os
from dotenv import load_dotenv
load_dotenv()

key = os.getenv("DEEPSEEK_API_KEY", "")
print(f"Key 长度: {len(key)}, 前缀: {key[:8] if key else '空！！！'}")

from openai import OpenAI
client = OpenAI(api_key=key, base_url="https://api.deepseek.com")
try:
    r = client.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "user", "content": "你好，回复ok"}],
        timeout=15,
    )
    print("✅ 成功:", r.choices[0].message.content)
except Exception as e:
    print("❌ 失败:", e)