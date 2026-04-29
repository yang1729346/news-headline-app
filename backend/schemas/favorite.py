from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime


class FavoriteCheckResponse(BaseModel):
    isFavorite: bool


class FavoriteAddRequest(BaseModel):
    newsId: int


class FavoriteItemResponse(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    image: Optional[str] = None
    author: Optional[str] = None
    publishTime: datetime = Field(validation_alias='publish_time', serialization_alias='publishTime')
    views: int = 0
    favoriteTime: datetime = Field(validation_alias='created_at', serialization_alias='favoriteTime')

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class FavoriteListResponse(BaseModel):
    total: int
    list: List[FavoriteItemResponse]
