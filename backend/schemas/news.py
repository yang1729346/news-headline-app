from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class CategoryResponse(BaseModel):
    id: int
    name: str
    sort_order: int

    model_config = ConfigDict(from_attributes=True)


class NewsItemResponse(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    image: Optional[str] = None
    author: Optional[str] = None
    publishTime: datetime = Field(validation_alias='publish_time', serialization_alias='publishTime')
    categoryId: int = Field(validation_alias='category_id', serialization_alias='categoryId')
    views: int = 0

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class RelatedNewsItem(BaseModel):
    id: int
    title: str
    image: Optional[str] = None


class NewsDetailResponse(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    content: str
    image: Optional[str] = None
    author: Optional[str] = None
    publishTime: datetime = Field(validation_alias='publish_time', serialization_alias='publishTime')
    categoryId: int = Field(validation_alias='category_id', serialization_alias='categoryId')
    views: int = 0
    relatedNews: List[RelatedNewsItem] = []

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
