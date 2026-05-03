import os
from dotenv import load_dotenv
from contextlib import asynccontextmanager

# 加载 .env 文件（项目根目录）
env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
load_dotenv(env_path)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import news, users, favorite, history, ai
from utils.cache import close_redis


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动：Redis 连接为懒加载，此处无需额外操作
    yield
    # 关闭：释放 Redis 连接池
    await close_redis()


app = FastAPI(title="新闻头条 API", description="新闻头条后端服务", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {"message": "新闻头条 API 服务运行中", "status": "ok"}


# 注册路由
app.include_router(news.router)
app.include_router(users.router)
app.include_router(favorite.router)
app.include_router(history.router)
app.include_router(ai.router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8001, reload=True)
