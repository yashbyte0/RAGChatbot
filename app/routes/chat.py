from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.orm import Session
from typing import Optional
from ..core.database import get_db
from ..schemas.chat import ChatMessage, ChatResponse
from ..services.chatbot_service import ChatbotService
from ..services.rag_service import rag_service
from ..utils.dependencies import get_current_user
from ..models.user import User
import json
import logging

router = APIRouter(prefix="/chat", tags=["Chat"])
logger = logging.getLogger(__name__)


@router.post("/query", response_model=ChatResponse)
async def chat_query(
    message: ChatMessage,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Send a message to chatbot (authenticated user)"""
    # Verify chatbot ownership
    chatbot = ChatbotService.get_chatbot_by_id(message.chatbot_id, current_user.id, db)
    if not chatbot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chatbot not found"
        )

    try:
        # Get conversation history
        history = ChatbotService.get_conversation_history(
            chatbot_id=message.chatbot_id,
            session_id=message.session_id,
            limit=5,
            db=db
        )

        history_list = [
            {"user_message": conv.user_message, "bot_response": conv.bot_response}
            for conv in reversed(history)
        ]

        # Generate response
        result = await rag_service.generate_response(
            chatbot_id=message.chatbot_id,
            query=message.message,
            conversation_history=history_list
        )

        # Save conversation
        ChatbotService.save_conversation(
            chatbot_id=message.chatbot_id,
            session_id=message.session_id,
            user_message=message.message,
            bot_response=result["response"],
            sources=json.dumps(result["sources"]),
            db=db
        )

        return result

    except Exception as e:
        logger.error(f"Chat query error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate response: {str(e)}"
        )


@router.post("/public/query", response_model=ChatResponse)
async def public_chat_query(
    message: ChatMessage,
    x_api_key: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    """Public endpoint for embedded chatbot (requires API key)"""
    # Get chatbot by API key
    api_key = message.api_key or x_api_key

    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key required"
        )

    chatbot = ChatbotService.get_chatbot_by_api_key(api_key, db)
    if not chatbot:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )

    try:
        # Get conversation history
        history = ChatbotService.get_conversation_history(
            chatbot_id=chatbot.id,
            session_id=message.session_id,
            limit=5,
            db=db
        )

        history_list = [
            {"user_message": conv.user_message, "bot_response": conv.bot_response}
            for conv in reversed(history)
        ]

        # Generate response
        result = await rag_service.generate_response(
            chatbot_id=chatbot.id,
            query=message.message,
            conversation_history=history_list
        )

        # Save conversation
        ChatbotService.save_conversation(
            chatbot_id=chatbot.id,
            session_id=message.session_id,
            user_message=message.message,
            bot_response=result["response"],
            sources=json.dumps(result["sources"]),
            db=db
        )

        return result

    except Exception as e:
        logger.error(f"Public chat query error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate response: {str(e)}"
        )
