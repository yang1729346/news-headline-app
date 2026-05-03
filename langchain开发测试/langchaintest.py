import os
from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv())

from langchain.agents import create_agent
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
agent = create_agent(model="deepseek-chat",
                     system_prompt='你是一个代码助手，帮助我写代码')
for token,meatdata in agent.stream({"messages":[HumanMessage(content="写一个基本问候代码")]},
                                   stream_mode="messages"):
 print(token.content, end="", flush=True)