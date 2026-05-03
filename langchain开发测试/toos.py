import os
from dotenv import load_dotenv, find_dotenv
# 1. 加载环境变量
load_dotenv(find_dotenv())
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage

# 使用tavily来做搜索工具
from langchain_tavily import TavilySearch
search_tool = TavilySearch(
    max_results=5,
    topic="general",
)
# 2. 创建Agent并使用工具
from langchain.agents import create_agent
agent = create_agent(model="deepseek-chat",
                        tools=[search_tool],
                        system_prompt="根据工具的结果来回答用户的问题")
# 3. 与代理进行对话
response = agent.stream({"messages":HumanMessage(content="请帮我搜索一下关于人工智能的最新信息,请结构化输出，确定来源。 不用输出太多")}
                                   ,stream_mode="messages" )
for token,metadata in response:
    print(token.content, end="", flush=True)
    