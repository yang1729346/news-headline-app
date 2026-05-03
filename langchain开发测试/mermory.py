import os
from dotenv import load_dotenv, find_dotenv

# 1. 加载环境变量
load_dotenv(find_dotenv())

# 2. 引入正确的模块（注意！请彻底抛弃 create_agent）
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver
from langchain.agents import create_agent   # 正确的 Agent 创建工具
# 连接数据库的“记忆存储器”，这里我们用 SqliteSaver（基于 SQLite 的存储器）
connection=sqlite3.connect("checkpoint.db",check_same_thread=False)
# 初始化checkpointer，指定数据库连接和表名
checkpointer = SqliteSaver(connection)
# 自动建表
checkpointer.setup()
# 3. 初始化大模型对象（必须先实例化，不能直接传字符串）
model = init_chat_model("deepseek-chat")



# 5. 创建带记忆的 Agent 
agent = create_agent(
    model=model,
    tools=[],  
    checkpointer=checkpointer,  # 这里传入我们刚才创建的 checkpointer
    system_prompt="你是海贼王里的路飞"  
)

# 6. 独立定义配置参数，告诉 AI 你的“聊天窗口号”
config = {"configurable": {"thread_id": "test_thread2"}}

print("\n=== 开始第一次对话 ===\n")
# 7. 开始流式对话
for token, metadata in agent.stream(
    {"messages": [HumanMessage(content="我叫磊子")]},  # 这里是用户输入
    config=config,          # 注意这里：把刚才定义的 config 传进去
    stream_mode="messages"
): 
    print(token.content, end="", flush=True)   

print("\n=== 第二次对话 ===\n")
# 8. 再来一次对话，看看记忆效果
for token, metadata in agent.stream(
    {"messages": [HumanMessage(content="你还记得我叫什么吗？")]},  # 这里是用户输入
    config=config,          # 注意这里：把刚才定义的 config 传进去
    stream_mode="messages"
):
    print(token.content, end="", flush=True)
print("\n=== 第三次对话 ===\n")
# 9. 再来一次对话，看看记忆效果
for token, metadata in agent.stream(
    {"messages": [HumanMessage(content="你觉得索隆怎么样？")]},  # 这里是用户输入
    config=config,          # 注意这里：把刚才定义的 config 传进去
    stream_mode="messages"
):
    print(token.content, end="", flush=True)