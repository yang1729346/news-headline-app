import os
from dotenv import load_dotenv, find_dotenv
# 1. 加载环境变量
load_dotenv(find_dotenv())
    
from langchain.agents import create_agent
from langchain.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
# 2.定义工具
@tool
def get_current_weather(location: str) -> str:
    """获取当前天气"""
    return f"{location}的当前天气是晴朗，温度25摄氏度。"
agent = create_agent(model="deepseek-chat", 
                     tools=[ get_current_weather],
                     system_prompt="你是一个天气助手，可以使用工具获取当前天气信息。")

# 3.与代理进行对话  
response = agent.invoke({"messages": 
                         [SystemMessage(content="你是一个天气助手，可以使用工具获取当前天气信息。"),
                         HumanMessage(content="请告诉我北京的当前天气。")
                         ]})
for message in response["messages"]:
    message.pretty_print()