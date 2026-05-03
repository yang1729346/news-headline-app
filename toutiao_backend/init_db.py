import asyncio

# 导入所有模型，确保表被创建
from models.news import Base
from models.users import User  # noqa: F401
from models.favorite import Favorite  # noqa: F401
from models.history import History  # noqa: F401
from config.db_conf import async_engine


async def init_db():
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("所有数据库表创建成功！")


if __name__ == "__main__":
    asyncio.run(init_db())
