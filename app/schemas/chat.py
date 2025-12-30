from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class ChatMessage(BaseModel):
    chatbot_id: Optional[int] = None
    api_key: Optional[str] = None
    session_id: str
    message: str


class ChatResponse(BaseModel):
    response: str
    sources: Optional[List[dict]] = None


class ConversationHistory(BaseModel):
    id: int
    user_message: str
    bot_response: str
    created_at: datetime

    class Config:
        from_attributes = True
