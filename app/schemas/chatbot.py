from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class ChatbotBase(BaseModel):
    name: str


class ChatbotCreate(ChatbotBase):
    pass


class ChatbotResponse(ChatbotBase):
    id: int
    api_key: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class ChatbotUpdate(BaseModel):
    name: Optional[str] = None
    is_active: Optional[bool] = None
