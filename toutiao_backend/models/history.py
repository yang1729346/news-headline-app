from sqlalchemy import Integer, Index, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from models.news import Base
from datetime import datetime


class History(Base):
    __tablename__ = "histories"
    __table_args__ = (
        Index('idx_history_user_viewed', 'user_id', 'viewed_at'),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="历史ID")
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, comment="用户ID")
    news_id: Mapped[int] = mapped_column(Integer, nullable=False, comment="新闻ID")
    viewed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, comment="浏览时间")
