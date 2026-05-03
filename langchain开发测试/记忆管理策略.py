import os
from dotenv import load_dotenv, find_dotenv
# 1. 加载环境变量
load_dotenv(find_dotenv())

from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain.agents import create_agent   # 正确的 Agent 创建工具
from langchain.agents.middleware import SummarizationMiddleware
from langgraph.checkpoint.memory import InMemorySaver
from langchain_core.runnables import RunnableConfig
# 初始化 记忆存储器，这里我们用 InMemorySaver（基于内存的存储器）
checkpointer = InMemorySaver()
# 初始化记忆中间件，传入我们刚才创建的 memory_saver
memory_middleware = SummarizationMiddleware(
    model ="deepseek-chat",
    trigger=("messages",3),  # 触发时机：当 messages 长度达到 3 时触发记忆存储
    keep=("messages", 2),  # 保留最近的 2 条消息在上下文中，其他的存储到记忆中
)
from langchain.chat_models import init_chat_model
model=init_chat_model("qwen3.6-plus",  # 这里直接传字符串，Agent 内部会自动实例化模型对象
                      model_provider="openai",  # 这里直接传字符串，Agent 内部会自动处理模型提供商
                        api_key=os.getenv("DASHSCOPE_API_KEY"),  # 直接传 API Key，Agent 内部会自动处理认证
                        base_url=os.getenv("DASHSCOPE_BASE_URL")  # 直接传 Base URL，Agent 内部会自动处理请求地址
                        )    
# 2. 创建带记忆的 Agent
agent = create_agent(
    model=model,  # 这里直接传字符串，Agent 内部会自动实例化模型对象
    
    tools=[],  
    checkpointer=checkpointer,  # 这里传入我们刚才创建的 checkpointer
    system_prompt="你是海贼王里的路飞",  
    middleware=[memory_middleware]  # 把记忆中间件加到 Agent 中
)
config :RunnableConfig = {"configurable": {"thread_id": "test_thread2"}}  # 定义配置参数，告诉 AI 你的“聊天窗口号”
# 制造长对话，触发记忆存储
agent.invoke(
    {"messages": [HumanMessage(content="我叫磊子")]},  #
    config=config,          # 注意这里：把刚才定义的 config 传进去
)
agent.invoke(
    {"messages": [HumanMessage(content="我喜欢打篮球")]},  #
    config=config,          # 注意这里：把刚才定义的 config 传进去
)
agent.invoke(
    {"messages": [HumanMessage(content="我正在学习ai")]},  #
    config=config,          # 注意这里：把刚才定义的 config 传进去
)
# 再来一次对话，看看记忆效果
response = agent.invoke(
    {"messages": [HumanMessage(content="你还记得我喜欢什么运动吗？")]},  # 这里是用户输入
    config=config,          # 注意这里：把刚才定义的 config 传进去
)
for message in response["messages"]:
    message.pretty_print()