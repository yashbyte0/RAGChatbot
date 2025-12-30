from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from ..core.database import get_db
from ..schemas.chatbot import ChatbotCreate, ChatbotResponse, ChatbotUpdate
from ..services.chatbot_service import ChatbotService
from ..utils.dependencies import get_current_user
from ..models.user import User

router = APIRouter(prefix="/chatbots", tags=["Chatbots"])


@router.post("", response_model=ChatbotResponse, status_code=status.HTTP_201_CREATED)
async def create_chatbot(
    chatbot_data: ChatbotCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new chatbot"""
    chatbot = ChatbotService.create_chatbot(current_user.id, chatbot_data.name, db)
    return chatbot


@router.get("", response_model=List[ChatbotResponse])
async def get_chatbots(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all chatbots for current user"""
    chatbots = ChatbotService.get_user_chatbots(current_user.id, db)
    return chatbots


@router.get("/{chatbot_id}", response_model=ChatbotResponse)
async def get_chatbot(
    chatbot_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get specific chatbot"""
    chatbot = ChatbotService.get_chatbot_by_id(chatbot_id, current_user.id, db)
    if not chatbot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chatbot not found"
        )
    return chatbot


@router.patch("/{chatbot_id}", response_model=ChatbotResponse)
async def update_chatbot(
    chatbot_id: int,
    update_data: ChatbotUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update chatbot"""
    chatbot = ChatbotService.update_chatbot(
        chatbot_id,
        current_user.id,
        update_data.name,
        update_data.is_active,
        db
    )
    if not chatbot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chatbot not found"
        )
    return chatbot


@router.delete("/{chatbot_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_chatbot(
    chatbot_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete chatbot"""
    success = ChatbotService.delete_chatbot(chatbot_id, current_user.id, db)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chatbot not found"
        )
    return None
