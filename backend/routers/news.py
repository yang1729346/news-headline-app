from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from config.db_conf import get_db
from crud.news import (
    get_categories as get_categories_crud,
    get_news_list as get_news_list_crud,
    get_news_detail as get_news_detail_crud,
    get_related_news as get_related_news_crud,
)
from schemas.news import (
    CategoryResponse,
    NewsItemResponse,
    NewsDetailResponse,
    RelatedNewsItem,
)
from sqlalchemy import select, func
from models.news import News

from utils.cache import get_cache, set_cache

router = APIRouter(prefix="/api/news", tags=["news"])

# 缓存 Key 与 TTL（秒）
CACHE_KEY_CATEGORIES = "news:categories"
CACHE_TTL_CATEGORIES = 7200  # 2 小时
CACHE_TTL_LIST = 1800  # 30 分钟
CACHE_TTL_DETAIL = 3600  # 1 小时


@router.get("/categories")
async def get_categories(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    # 尝试从缓存读取
    cached = await get_cache(CACHE_KEY_CATEGORIES)
    if cached is not None:
        return cached

    categories = await get_categories_crud(db, skip, limit)
    result = {
        "code": 200,
        "data": [CategoryResponse.model_validate(c).model_dump() for c in categories],
        "message": "获取新闻分类",
    }
    # 写入缓存
    await set_cache(CACHE_KEY_CATEGORIES, result, CACHE_TTL_CATEGORIES)
    return result


@router.get("/list")
async def get_news_list(
    categoryId: int = Query(..., alias="categoryId"),
    page: int = 1,
    pageSize: int = Query(10, le=100, alias="pageSize"),
    db: AsyncSession = Depends(get_db),
):
    # 缓存键按分类+分页区分
    cache_key = f"news:list:{categoryId}:{page}:{pageSize}"
    cached = await get_cache(cache_key)
    if cached is not None:
        return cached

    offset = (page - 1) * pageSize
    news_list = await get_news_list_crud(db, categoryId, offset, pageSize)

    # 查询总量
    count_stmt = select(func.count()).select_from(News).filter(News.category_id == categoryId)
    total = await db.scalar(count_stmt) or 0

    result = {
        "code": 200,
        "data": {
            "total": total,
            "list": [NewsItemResponse.model_validate(n).model_dump(by_alias=True) for n in news_list],
            "hasMore": (offset + pageSize) < total,
        },
        "message": "获取新闻列表",
    }
    await set_cache(cache_key, result, CACHE_TTL_LIST)
    return result


@router.get("/detail")
async def get_news_detail(id: int = Query(...), db: AsyncSession = Depends(get_db)):
    cache_key = f"news:detail:{id}"
    cached = await get_cache(cache_key)
    if cached is not None:
        return cached

    news = await get_news_detail_crud(db, id)
    if not news:
        return {"code": 404, "message": "新闻不存在", "data": None}

    # 获取相关推荐（同分类下随机3条）
    related = await get_related_news_crud(db, news.category_id, news.id, 3)
    related_items = [
        RelatedNewsItem(id=r.id, title=r.title, image=r.image) for r in related
    ]

    detail = NewsDetailResponse.model_validate(news)
    detail.relatedNews = related_items

    result = {
        "code": 200,
        "data": detail.model_dump(by_alias=True),
        "message": "获取新闻详情",
    }
    await set_cache(cache_key, result, CACHE_TTL_DETAIL)
    return result
