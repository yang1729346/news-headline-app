import os
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import httpx

router = APIRouter(prefix="/api/ai", tags=["AI问答"])

DASHSCOPE_BASE_URL = os.getenv(
    "DASHSCOPE_BASE_URL",
    "https://dashscope.aliyuncs.com/compatible-mode/v1",
)
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")

# AI 系统提示词（可通过环境变量 AI_SYSTEM_PROMPT 自定义）
DEFAULT_SYSTEM_PROMPT = "你是一个专业的新闻助手，帮助用户了解新闻资讯、分析新闻内容。回答简洁准确，基于事实。"
SYSTEM_PROMPT = os.getenv("AI_SYSTEM_PROMPT", DEFAULT_SYSTEM_PROMPT)


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage]


@router.post("/chat")
async def ai_chat(body: ChatRequest):
    if not DASHSCOPE_API_KEY:
        raise HTTPException(status_code=500, detail="API Key 未配置")

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for m in body.messages:
        # 跳过前端可能自带的 system 消息，避免重复
        if m.role != "system":
            messages.append({"role": m.role, "content": m.content})

    async def generate():
        async with httpx.AsyncClient(timeout=60.0) as client:
            async with client.stream(
                "POST",
                f"{DASHSCOPE_BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {DASHSCOPE_API_KEY}",
                    "Content-Type": "application/json",
                    "X-DashScope-SSE": "enable",
                },
                json={
                    "model": "qwen3-max-preview",
                    "messages": messages,
                    "stream": True,
                },
            ) as response:
                if response.status_code != 200:
                    error_body = await response.aread()
                    yield f"data: {error_body.decode()}\n\n"
                    return
                async for chunk in response.aiter_bytes():
                    yield chunk

    return StreamingResponse(generate(), media_type="text/event-stream")
