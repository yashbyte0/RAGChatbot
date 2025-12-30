from pydantic import BaseModel, HttpUrl
from datetime import datetime
from typing import Optional


class DocumentBase(BaseModel):
    name: str
    type: str  # pdf, url, text


class DocumentUpload(BaseModel):
    chatbot_id: int
    name: str


class DocumentURL(BaseModel):
    chatbot_id: int
    url: HttpUrl
    name: Optional[str] = None


class DocumentText(BaseModel):
    chatbot_id: int
    text: str
    name: str


class DocumentResponse(DocumentBase):
    id: int
    chatbot_id: int
    status: str
    chunk_count: int
    source: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True
