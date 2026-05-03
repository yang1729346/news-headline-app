import hashlib
import secrets
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from config.db_conf import get_db
from crud import users as user_crud
from schemas.users import (
    LoginRequest,
    RegisterRequest,
    UserLoginResponse,
    UserResponse,
    UpdateBioRequest,
    PasswordRequest,
)
from utils.auth import get_current_user
from models.users import User

router = APIRouter(prefix="/api/user", tags=["用户"])


def _hash_password(password: str) -> str:
    salt = "toutiao_news_salt_2024"
    return hashlib.sha256(f"{password}{salt}".encode()).hexdigest()


def _generate_token() -> str:
    return secrets.token_hex(32)


@router.post("/login")
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    user = await user_crud.get_user_by_username(db, body.username)
    if not user:
        raise HTTPException(status_code=400, detail="用户不存在")

    if user.password_hash != _hash_password(body.password):
        raise HTTPException(status_code=400, detail="密码错误")

    # 生成新 token
    user.token = _generate_token()
    await db.flush()

    return {
        "code": 200,
        "data": UserLoginResponse(
            userInfo=UserResponse(id=user.id, username=user.username, bio=user.bio),
            token=user.token,
        ).model_dump(),
        "message": "登录成功",
    }


@router.post("/register")
async def register(body: RegisterRequest, db: AsyncSession = Depends(get_db)):
    existing = await user_crud.get_user_by_username(db, body.username)
    if existing:
        raise HTTPException(status_code=400, detail="用户名已存在")

    token = _generate_token()
    user = await user_crud.create_user(
        db,
        username=body.username,
        password_hash=_hash_password(body.password),
        token=token,
    )

    return {
        "code": 200,
        "data": UserLoginResponse(
            userInfo=UserResponse(id=user.id, username=user.username, bio=user.bio),
            token=token,
        ).model_dump(),
        "message": "注册成功",
    }


@router.get("/info")
async def get_user_info(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return {
        "code": 200,
        "data": UserResponse(
            id=current_user.id, username=current_user.username, bio=current_user.bio
        ).model_dump(),
        "message": "获取用户信息成功",
    }


@router.put("/update")
async def update_bio(
    body: UpdateBioRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await user_crud.update_user_bio(db, current_user.id, body.bio)
    return {"code": 200, "message": "更新个人简介成功"}


@router.put("/password")
async def update_password(
    body: PasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.password_hash != _hash_password(body.oldPassword):
        raise HTTPException(status_code=400, detail="原密码错误")

    await user_crud.update_user_password(db, current_user.id, _hash_password(body.newPassword))
    return {"code": 200, "message": "密码修改成功"}
