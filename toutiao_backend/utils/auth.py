from fastapi import Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from config.db_conf import get_db
from crud.users import get_user_by_token
from models.users import User


async def get_current_user(
    authorization: str = Header(None),
    db: AsyncSession = Depends(get_db)
) -> User:
    """从 Authorization header 提取 token 并验证用户身份。"""
    if not authorization:
        raise HTTPException(status_code=401, detail="未登录")
    user = await get_user_by_token(db, authorization)
    if not user:
        raise HTTPException(status_code=401, detail="登录已过期，请重新登录")
    return user
