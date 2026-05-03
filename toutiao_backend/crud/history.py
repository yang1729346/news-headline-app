from typing import List
from datetime import datetime
from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.news import News
from models.history import History


async def add_history(db: AsyncSession, user_id: int, news_id: int) -> History:
    # 如果已存在相同记录，先删除（保持浏览时间最新）
    stmt = delete(History).filter(
        History.user_id == user_id,
        History.news_id == news_id
    )
    await db.execute(stmt)

    history = History(user_id=user_id, news_id=news_id)
    db.add(history)
    await db.flush()
    return history


async def clear_history(db: AsyncSession, user_id: int) -> None:
    stmt = delete(History).filter(History.user_id == user_id)
    await db.execute(stmt)
    await db.flush()


async def remove_history(db: AsyncSession, history_id: int, user_id: int) -> bool:
    stmt = delete(History).filter(
        History.id == history_id,
        History.user_id == user_id
    )
    result = await db.execute(stmt)
    await db.flush()
    return result.rowcount > 0


async def get_history_list(db: AsyncSession, user_id: int, skip: int = 0, limit: int = 50):
    """返回 (items, total) 其中 items 是 (History, News) 元组列表"""
    # 查询总数
    count_stmt = select(func.count()).select_from(History).filter(History.user_id == user_id)
    total = await db.scalar(count_stmt) or 0

    # 联表查询
    stmt = (
        select(History, News)
        .join(News, History.news_id == News.id)
        .filter(History.user_id == user_id)
        .order_by(History.viewed_at.desc())
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(stmt)
    rows = result.all()

    return rows, total
