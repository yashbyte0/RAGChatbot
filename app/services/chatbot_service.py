from sqlalchemy.orm import Session
from ..models.user import Chatbot, Document, Conversation
from ..core.security import generate_api_key
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)


class ChatbotService:
    @staticmethod
    def create_chatbot(user_id: int, name: str, db: Session) -> Chatbot:
        """Create a new chatbot for user"""
        api_key = generate_api_key()

        chatbot = Chatbot(
            user_id=user_id,
            name=name,
            api_key=api_key
        )

        db.add(chatbot)
        db.commit()
        db.refresh(chatbot)

        logger.info(f"Created chatbot {chatbot.id} for user {user_id}")
        return chatbot

    @staticmethod
    def get_user_chatbots(user_id: int, db: Session) -> List[Chatbot]:
        """Get all chatbots for a user"""
        return db.query(Chatbot).filter(Chatbot.user_id == user_id).all()

    @staticmethod
    def get_chatbot_by_id(chatbot_id: int, user_id: int, db: Session) -> Optional[Chatbot]:
        """Get specific chatbot by ID"""
        return db.query(Chatbot).filter(
            Chatbot.id == chatbot_id,
            Chatbot.user_id == user_id
        ).first()

    @staticmethod
    def get_chatbot_by_api_key(api_key: str, db: Session) -> Optional[Chatbot]:
        """Get chatbot by API key"""
        return db.query(Chatbot).filter(
            Chatbot.api_key == api_key,
            Chatbot.is_active == True
        ).first()

    @staticmethod
    def update_chatbot(
        chatbot_id: int,
        user_id: int,
        name: Optional[str],
        is_active: Optional[bool],
        db: Session
    ) -> Optional[Chatbot]:
        """Update chatbot"""
        chatbot = ChatbotService.get_chatbot_by_id(chatbot_id, user_id, db)
        if not chatbot:
            return None

        if name is not None:
            chatbot.name = name
        if is_active is not None:
            chatbot.is_active = is_active

        db.commit()
        db.refresh(chatbot)
        return chatbot

    @staticmethod
    def delete_chatbot(chatbot_id: int, user_id: int, db: Session) -> bool:
        """Delete chatbot"""
        chatbot = ChatbotService.get_chatbot_by_id(chatbot_id, user_id, db)
        if not chatbot:
            return False

        db.delete(chatbot)
        db.commit()
        return True

    @staticmethod
    def create_document(
        chatbot_id: int,
        name: str,
        doc_type: str,
        source: Optional[str],
        db: Session
    ) -> Document:
        """Create document record"""
        document = Document(
            chatbot_id=chatbot_id,
            name=name,
            type=doc_type,
            source=source,
            status="processing"
        )

        db.add(document)
        db.commit()
        db.refresh(document)

        return document

    @staticmethod
    def update_document_status(
        document_id: int,
        status: str,
        chunk_count: int,
        db: Session
    ):
        """Update document status after processing"""
        document = db.query(Document).filter(Document.id == document_id).first()
        if document:
            document.status = status
            document.chunk_count = chunk_count
            db.commit()

    @staticmethod
    def get_chatbot_documents(chatbot_id: int, db: Session) -> List[Document]:
        """Get all documents for a chatbot"""
        return db.query(Document).filter(Document.chatbot_id == chatbot_id).all()

    @staticmethod
    def save_conversation(
        chatbot_id: int,
        session_id: str,
        user_message: str,
        bot_response: str,
        sources: str,
        db: Session
    ):
        """Save conversation to database"""
        conversation = Conversation(
            chatbot_id=chatbot_id,
            session_id=session_id,
            user_message=user_message,
            bot_response=bot_response,
            sources=sources
        )

        db.add(conversation)
        db.commit()

    @staticmethod
    def get_conversation_history(
        chatbot_id: int,
        session_id: str,
        limit: int,
        db: Session
    ) -> List[Conversation]:
        """Get conversation history"""
        return db.query(Conversation).filter(
            Conversation.chatbot_id == chatbot_id,
            Conversation.session_id == session_id
        ).order_by(Conversation.created_at.desc()).limit(limit).all()
