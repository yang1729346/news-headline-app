from typing import List, Optional
from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.news import News
from models.favorite import Favorite


async def check_favorite(db: AsyncSession, user_id: int, news_id: int) -> bool:
    stmt = select(Favorite).filter(
        Favorite.user_id == user_id,
        Favorite.news_id == news_id
    )
    result = await db.execute(stmt)
    return result.scalars().first() is not None


async def add_favorite(db: AsyncSession, user_id: int, news_id: int) -> Optional[Favorite]:
    existing = await check_favorite(db, user_id, news_id)
    if existing:
        return None
    fav = Favorite(user_id=user_id, news_id=news_id)
    db.add(fav)
    await db.flush()
    return fav


async def remove_favorite(db: AsyncSession, user_id: int, news_id: int) -> bool:
    stmt = delete(Favorite).filter(
        Favorite.user_id == user_id,
        Favorite.news_id == news_id
    )
    result = await db.execute(stmt)
    await db.flush()
    return result.rowcount > 0


async def clear_favorites(db: AsyncSession, user_id: int) -> None:
    stmt = delete(Favorite).filter(Favorite.user_id == user_id)
    await db.execute(stmt)
    await db.flush()


async def get_favorite_list(db: AsyncSession, user_id: int, skip: int = 0, limit: int = 10):
    """返回 (items, total) 其中 items 是 (Favorite, News) 元组列表"""
    # 查询总数
    count_stmt = select(func.count()).select_from(Favorite).filter(Favorite.user_id == user_id)
    total = await db.scalar(count_stmt) or 0

    # 联表查询
    stmt = (
        select(Favorite, News)
        .join(News, Favorite.news_id == News.id)
        .filter(Favorite.user_id == user_id)
        .order_by(Favorite.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(stmt)
    rows = result.all()

    return rows, total
