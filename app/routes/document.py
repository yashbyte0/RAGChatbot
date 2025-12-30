from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List
from ..core.database import get_db
from ..schemas.document import DocumentResponse, DocumentURL, DocumentText
from ..services.chatbot_service import ChatbotService
from ..services.document_service import DocumentService
from ..services.qdrant_service import qdrant_service
from ..utils.dependencies import get_current_user
from ..models.user import User
import logging

router = APIRouter(prefix="/documents", tags=["Documents"])
logger = logging.getLogger(__name__)


@router.post("/upload-pdf", response_model=DocumentResponse)
async def upload_pdf(
    chatbot_id: int = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload and process PDF document"""
    # Verify chatbot ownership
    chatbot = ChatbotService.get_chatbot_by_id(chatbot_id, current_user.id, db)
    if not chatbot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chatbot not found"
        )

    # Validate file type
    if not file.filename.endswith('.pdf'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are allowed"
        )

    try:
        # Read file content
        content = await file.read()

        # Create document record
        document = ChatbotService.create_document(
            chatbot_id=chatbot_id,
            name=file.filename,
            doc_type="pdf",
            source=file.filename,
            db=db
        )

        # Process document in background (in production, use Celery or similar)
        doc_service = DocumentService()
        chunks = await doc_service.process_document(content=content, doc_type="pdf")

        # Insert into Milvus
        chunk_count = await qdrant_service.insert_documents(
            chatbot_id=chatbot_id,
            document_id=document.id,
            chunks=chunks
        )

        # Update document status
        ChatbotService.update_document_status(
            document.id,
            "completed",
            chunk_count,
            db
        )

        db.refresh(document)
        return document

    except Exception as e:
        logger.error(f"PDF upload error: {str(e)}")
        # Update document status to failed
        if 'document' in locals():
            ChatbotService.update_document_status(document.id, "failed", 0, db)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process PDF: {str(e)}"
        )


@router.post("/upload-url", response_model=DocumentResponse)
async def upload_url(
    url_data: DocumentURL,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Crawl and process URL"""
    # Verify chatbot ownership
    chatbot = ChatbotService.get_chatbot_by_id(url_data.chatbot_id, current_user.id, db)
    if not chatbot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chatbot not found"
        )

    try:
        # Create document record
        document_name = url_data.name or str(url_data.url)
        document = ChatbotService.create_document(
            chatbot_id=url_data.chatbot_id,
            name=document_name,
            doc_type="url",
            source=str(url_data.url),
            db=db
        )

        # Process URL
        doc_service = DocumentService()
        chunks = await doc_service.process_document(url=str(url_data.url), doc_type="url")

        # Insert into Milvus
        chunk_count = await qdrant_service.insert_documents(
            chatbot_id=url_data.chatbot_id,
            document_id=document.id,
            chunks=chunks
        )

        # Update document status
        ChatbotService.update_document_status(
            document.id,
            "completed",
            chunk_count,
            db
        )

        db.refresh(document)
        return document

    except Exception as e:
        logger.error(f"URL upload error: {str(e)}")
        if 'document' in locals():
            ChatbotService.update_document_status(document.id, "failed", 0, db)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process URL: {str(e)}"
        )


@router.post("/upload-text", response_model=DocumentResponse)
async def upload_text(
    text_data: DocumentText,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Process raw text"""
    # Verify chatbot ownership
    chatbot = ChatbotService.get_chatbot_by_id(text_data.chatbot_id, current_user.id, db)
    if not chatbot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chatbot not found"
        )

    try:
        # Create document record
        document = ChatbotService.create_document(
            chatbot_id=text_data.chatbot_id,
            name=text_data.name,
            doc_type="text",
            source=None,
            db=db
        )

        # Process text
        doc_service = DocumentService()
        chunks = await doc_service.process_document(text=text_data.text, doc_type="text")

        # Insert into Milvus
        chunk_count = await qdrant_service.insert_documents(
            chatbot_id=text_data.chatbot_id,
            document_id=document.id,
            chunks=chunks
        )

        # Update document status
        ChatbotService.update_document_status(
            document.id,
            "completed",
            chunk_count,
            db
        )

        db.refresh(document)
        return document

    except Exception as e:
        logger.error(f"Text upload error: {str(e)}")
        if 'document' in locals():
            ChatbotService.update_document_status(document.id, "failed", 0, db)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process text: {str(e)}"
        )


@router.get("/chatbot/{chatbot_id}", response_model=List[DocumentResponse])
async def get_chatbot_documents(
    chatbot_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all documents for a chatbot"""
    # Verify chatbot ownership
    chatbot = ChatbotService.get_chatbot_by_id(chatbot_id, current_user.id, db)
    if not chatbot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chatbot not found"
        )

    documents = ChatbotService.get_chatbot_documents(chatbot_id, db)
    return documents
