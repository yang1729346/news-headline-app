from sqlalchemy import String, Integer
from sqlalchemy.orm import Mapped, mapped_column
from models.news import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="用户ID")
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, comment="用户名")
    password_hash: Mapped[str] = mapped_column(String(128), nullable=False, comment="密码哈希")
    bio: Mapped[str] = mapped_column(String(200), default="这是我的个人简介", comment="个人简介")
    token: Mapped[str] = mapped_column(String(64), nullable=True, comment="登录令牌")
