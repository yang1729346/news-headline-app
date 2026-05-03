from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from config.db_conf import get_db
from crud import favorite as fav_crud
from schemas.favorite import (
    FavoriteCheckResponse,
    FavoriteAddRequest,
    FavoriteItemResponse,
    FavoriteListResponse,
)
from utils.auth import get_current_user
from models.users import User

router = APIRouter(prefix="/api/favorite", tags=["收藏"])


@router.get("/check")
async def check_favorite(
    newsId: int = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    is_fav = await fav_crud.check_favorite(db, current_user.id, newsId)
    return {
        "code": 200,
        "data": {"isFavorite": is_fav},
        "message": "检查收藏状态",
    }


@router.post("/add")
async def add_favorite(
    body: FavoriteAddRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await fav_crud.add_favorite(db, current_user.id, body.newsId)
    if result is None:
        return {"code": 200, "message": "已经收藏过了", "data": {}}
    return {"code": 200, "message": "收藏成功", "data": {}}


@router.delete("/remove")
async def remove_favorite(
    newsId: int = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await fav_crud.remove_favorite(db, current_user.id, newsId)
    return {"code": 200, "message": "取消收藏成功"}


@router.delete("/clear")
async def clear_favorites(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await fav_crud.clear_favorites(db, current_user.id)
    return {"code": 200, "message": "清空收藏成功"}


@router.get("/list")
async def get_favorite_list(
    page: int = Query(1, alias="page"),
    pageSize: int = Query(10, le=100, alias="pageSize"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    skip = (page - 1) * pageSize
    rows, total = await fav_crud.get_favorite_list(db, current_user.id, skip, pageSize)

    items = []
    for fav, news in rows:
        items.append(
            FavoriteItemResponse(
                id=news.id,
                title=news.title,
                description=news.description,
                image=news.image,
                author=news.author,
                publish_time=news.publish_time,
                views=news.views,
                created_at=fav.created_at,
            ).model_dump(by_alias=True)
        )

    return {
        "code": 200,
        "data": {"total": total, "list": items},
        "message": "获取收藏列表",
    }
