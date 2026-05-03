from typing import Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.news import News, Category


async def get_categories(db: AsyncSession, skip: int = 0, limit: int = 100):
    stmt = select(Category).offset(skip).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()


async def get_news_list(db: AsyncSession, category_id: int, skip: int = 0, limit: int = 10):
    stmt = (
        select(News)
        .filter(News.category_id == category_id)
        .order_by(News.publish_time.desc())
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(stmt)
    return result.scalars().all()


async def get_news_detail(db: AsyncSession, news_id: int) -> Optional[News]:
    stmt = select(News).filter(News.id == news_id)
    result = await db.execute(stmt)
    return result.scalars().first()


async def get_related_news(db: AsyncSession, category_id: int, exclude_id: int, limit: int = 3):
    stmt = (
        select(News)
        .filter(News.category_id == category_id, News.id != exclude_id)
        .order_by(func.rand())
        .limit(limit)
    )
    result = await db.execute(stmt)
    return result.scalars().all()
