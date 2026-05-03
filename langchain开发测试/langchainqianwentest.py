import os
import base64
from dotenv import load_dotenv, find_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage

# 1. 加载环境变量 (确保你的 .env 文件配置正确)
load_dotenv(find_dotenv())
api_key = os.getenv("DASHSCOPE_API_KEY")
base_url = os.getenv("DASHSCOPE_BASE_URL")

# ==========================================
# 2. 读取本地图片并转换为 Base64 格式
# ==========================================
# 【注意】请在当前项目文件夹下放一张图片，并把名字改成 test.jpg
image_path = "langchain开发测试/test.jpg" 

# 打开图片，读取数据，并转换为 Base64 编码的字符串
with open(image_path, "rb") as image_file:
    image_data = base64.b64encode(image_file.read()).decode("utf-8")

# 拼接成大模型能看懂的统一格式
image_url = f"data:image/jpeg;base64,{image_data}"


# ==========================================
# 3. 初始化视觉大模型 (Vision Model)
# ==========================================
# 【关键】必须换成支持识图的模型，比如 qwen3.6-plus
model = init_chat_model(
    "qwen3.6-plus",             
    model_provider="openai",   
    api_key=api_key,           
    base_url=base_url          
)


# ==========================================
# 4. 组装多模态消息并发给模型
# ==========================================
# 现在的 content 不再是简单的一句话，而是一个列表，包含文字和图片两部分
message = HumanMessage(
    content=[
        {"type": "text", "text": "描述下这张图片？"},
        {"type": "image_url", "image_url": {"url": image_url}}
    ]
)

print("正在努力看图中，请稍等片刻...")

# 直接调用模型，不需要任何 Agent
response = model.stream([message])

# 打印最终结果
print("\n=== AI 的识别结果 ===")
for chunk in response:
    print(chunk.content, end="", flush=True)