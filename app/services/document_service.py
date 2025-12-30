import PyPDF2
import requests
from bs4 import BeautifulSoup
from typing import List, Optional
import pytesseract
from pdf2image import convert_from_path
import io
import logging
from langchain.text_splitter import RecursiveCharacterTextSplitter
from ..core.config import settings

logger = logging.getLogger(__name__)


class DocumentService:
    def __init__(self):
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
        )

    async def extract_text_from_pdf(self, file_content: bytes) -> str:
        """Extract text from PDF using PyPDF2 and OCR fallback"""
        text = ""
        try:
            pdf_file = io.BytesIO(file_content)
            pdf_reader = PyPDF2.PdfReader(pdf_file)

            # Try regular text extraction first
            for page in pdf_reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"

            # If no text extracted, try OCR
            if not text.strip():
                logger.info("No text found, attempting OCR...")
                text = await self._ocr_pdf(file_content)

        except Exception as e:
            logger.error(f"PDF extraction error: {str(e)}")
            raise Exception(f"Failed to extract text from PDF: {str(e)}")

        return text

    async def _ocr_pdf(self, file_content: bytes) -> str:
        """Perform OCR on PDF pages"""
        try:
            # Note: This requires poppler-utils to be installed
            # For production, you might want to use a service like AWS Textract
            pdf_file = io.BytesIO(file_content)
            images = convert_from_path(pdf_file)

            text = ""
            for img in images:
                text += pytesseract.image_to_string(img) + "\n"

            return text
        except Exception as e:
            logger.error(f"OCR error: {str(e)}")
            return ""

    async def extract_text_from_url(self, url: str) -> str:
        """Crawl and extract text from URL"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer", "header"]):
                script.decompose()

            # Get text
            text = soup.get_text(separator='\n', strip=True)

            # Clean up whitespace
            lines = (line.strip() for line in text.splitlines())
            text = '\n'.join(line for line in lines if line)

            return text

        except Exception as e:
            logger.error(f"URL extraction error: {str(e)}")
            raise Exception(f"Failed to extract text from URL: {str(e)}")

    def chunk_text(self, text: str) -> List[str]:
        """Split text into chunks"""
        try:
            chunks = self.text_splitter.split_text(text)
            return chunks
        except Exception as e:
            logger.error(f"Chunking error: {str(e)}")
            raise Exception(f"Failed to chunk text: {str(e)}")

    async def process_document(
        self,
        content: bytes = None,
        url: str = None,
        text: str = None,
        doc_type: str = "pdf"
    ) -> List[str]:
        """Main method to process any document type"""
        extracted_text = ""

        if doc_type == "pdf" and content:
            extracted_text = await self.extract_text_from_pdf(content)
        elif doc_type == "url" and url:
            extracted_text = await self.extract_text_from_url(url)
        elif doc_type == "text" and text:
            extracted_text = text
        else:
            raise ValueError("Invalid document type or missing content")

        if not extracted_text.strip():
            raise Exception("No text could be extracted from the document")

        # Chunk the text
        chunks = self.chunk_text(extracted_text)

        return chunks
