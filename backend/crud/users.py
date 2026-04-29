from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.users import User


async def get_user_by_username(db: AsyncSession, username: str) -> Optional[User]:
    stmt = select(User).filter(User.username == username)
    result = await db.execute(stmt)
    return result.scalars().first()


async def get_user_by_token(db: AsyncSession, token: str) -> Optional[User]:
    stmt = select(User).filter(User.token == token)
    result = await db.execute(stmt)
    return result.scalars().first()


async def get_user_by_id(db: AsyncSession, user_id: int) -> Optional[User]:
    stmt = select(User).filter(User.id == user_id)
    result = await db.execute(stmt)
    return result.scalars().first()


async def create_user(db: AsyncSession, username: str, password_hash: str, token: str) -> User:
    user = User(username=username, password_hash=password_hash, token=token)
    db.add(user)
    await db.flush()
    return user


async def update_user_bio(db: AsyncSession, user_id: int, bio: str) -> Optional[User]:
    user = await get_user_by_id(db, user_id)
    if user:
        user.bio = bio
        await db.flush()
    return user


async def update_user_password(db: AsyncSession, user_id: int, password_hash: str) -> Optional[User]:
    user = await get_user_by_id(db, user_id)
    if user:
        user.password_hash = password_hash
        await db.flush()
    return user
