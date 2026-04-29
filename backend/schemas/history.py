from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime


class HistoryAddRequest(BaseModel):
    newsId: int


class HistoryItemResponse(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    image: Optional[str] = None
    author: Optional[str] = None
    publishTime: datetime = Field(validation_alias='publish_time', serialization_alias='publishTime')
    views: int = 0
    viewTime: datetime = Field(validation_alias='viewed_at', serialization_alias='viewTime')

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class HistoryListResponse(BaseModel):
    total: int
    list: List[HistoryItemResponse]
