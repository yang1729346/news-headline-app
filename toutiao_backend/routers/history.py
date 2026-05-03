from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from config.db_conf import get_db
from crud import history as hist_crud
from schemas.history import (
    HistoryAddRequest,
    HistoryItemResponse,
    HistoryListResponse,
)
from utils.auth import get_current_user
from utils.cache import get_cache, set_cache, delete_cache
from models.users import User

router = APIRouter(prefix="/api/history", tags=["浏览历史"])

CACHE_TTL_HISTORY = 300  # 5 分钟


def _history_cache_key(user_id: int) -> str:
    return f"history:list:{user_id}"


async def _clear_history_cache(user_id: int):
    """写入操作后清除该用户的历史缓存。"""
    await delete_cache(_history_cache_key(user_id))


@router.post("/add")
async def add_history(
    body: HistoryAddRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await hist_crud.add_history(db, current_user.id, body.newsId)
    await _clear_history_cache(current_user.id)
    return {"code": 200, "message": "记录浏览历史成功", "data": {}}


@router.delete("/clear")
async def clear_history(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await hist_crud.clear_history(db, current_user.id)
    await _clear_history_cache(current_user.id)
    return {"code": 200, "message": "清空浏览历史成功"}


@router.delete("/delete/{history_id}")
async def delete_history(
    history_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    success = await hist_crud.remove_history(db, history_id, current_user.id)
    if not success:
        return {"code": 404, "message": "记录不存在"}
    await _clear_history_cache(current_user.id)
    return {"code": 200, "message": "删除浏览历史成功"}


@router.get("/list")
async def get_history_list(
    page: int = Query(1, alias="page"),
    pageSize: int = Query(50, le=100, alias="pageSize"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    cache_key = _history_cache_key(current_user.id)
    cached = await get_cache(cache_key)
    if cached is not None:
        return cached

    skip = (page - 1) * pageSize
    rows, total = await hist_crud.get_history_list(db, current_user.id, skip, pageSize)

    items = []
    for hist, news in rows:
        items.append(
            HistoryItemResponse(
                id=news.id,
                title=news.title,
                description=news.description,
                image=news.image,
                author=news.author,
                publish_time=news.publish_time,
                views=news.views,
                viewed_at=hist.viewed_at,
            ).model_dump(by_alias=True)
        )

    result = {
        "code": 200,
        "data": {"total": total, "list": items},
        "message": "获取浏览历史",
    }
    await set_cache(cache_key, result, CACHE_TTL_HISTORY)
    return result
