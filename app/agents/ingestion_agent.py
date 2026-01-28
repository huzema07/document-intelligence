import os
from pathlib import Path
import json
from datetime import datetime
import pytesseract
from PIL import Image
import pdf2image
import pdfplumber
from app.core.logger import logger


class IngestionAgent:
    """
    Responsible for extracting text from uploaded documents.
    Handles both PDF and image files using OCR when necessary.
    """

    def __init__(self):
        self.supported_formats = ["pdf", "jpg", "jpeg", "png"]
        logger.info("IngestionAgent initialized")

    def process_document(self, file_path: str) -> dict:
        """
        Extract text from a document file.
        
        Args:
            file_path: Path to the uploaded file
            
        Returns:
            Dictionary with extracted text and metadata
        """
        try:
            file_ext = Path(file_path).suffix.lower().strip(".")
            logger.info(f"Processing document: {file_path} (type: {file_ext})")

            if file_ext == "pdf":
                text, metadata = self._extract_from_pdf(file_path)
            elif file_ext in ["jpg", "jpeg", "png"]:
                text, metadata = self._extract_from_image(file_path)
            else:
                raise ValueError(f"Unsupported file type: {file_ext}")

            return {
                "success": True,
                "text": text,
                "metadata": metadata,
                "file_path": file_path,
                "processed_at": datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"Error processing document {file_path}: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "file_path": file_path
            }

    def _extract_from_pdf(self, file_path: str) -> tuple:
        """Extract text from PDF using pdfplumber"""
        text_content = []
        page_count = 0

        try:
            with pdfplumber.open(file_path) as pdf:
                page_count = len(pdf.pages)
                for page_num, page in enumerate(pdf.pages, 1):
                    try:
                        text = page.extract_text()
                        if text:
                            text_content.append(f"--- Page {page_num} ---\n{text}")
                    except Exception as e:
                        logger.warning(f"Error extracting text from page {page_num}: {str(e)}")

        except Exception as e:
            logger.warning(f"pdfplumber extraction failed, trying pdf2image: {str(e)}")
            # Fallback to OCR via images
            text_content, page_count = self._extract_pdf_via_ocr(file_path)

        full_text = "\n".join(text_content)
        metadata = {
            "pages": page_count,
            "extraction_method": "pdfplumber" if text_content else "ocr",
            "character_count": len(full_text)
        }

        return full_text, metadata

    def _extract_pdf_via_ocr(self, file_path: str) -> tuple:
        """Extract text from PDF using OCR (for scanned PDFs)"""
        text_content = []
        try:
            images = pdf2image.convert_from_path(file_path)
            for page_num, image in enumerate(images, 1):
                text = pytesseract.image_to_string(image)
                if text.strip():
                    text_content.append(f"--- Page {page_num} ---\n{text}")
        except Exception as e:
            logger.error(f"PDF OCR extraction failed: {str(e)}")

        return text_content, len(text_content) if text_content else 0

    def _extract_from_image(self, file_path: str) -> tuple:
        """Extract text from image using Tesseract OCR"""
        try:
            image = Image.open(file_path)
            text = pytesseract.image_to_string(image)
            metadata = {
                "image_size": image.size,
                "image_format": image.format,
                "extraction_method": "tesseract_ocr",
                "character_count": len(text)
            }
            return text, metadata

        except Exception as e:
            logger.error(f"Image OCR extraction failed: {str(e)}")
            raise

    def validate_file(self, file_path: str, max_size: int = 50 * 1024 * 1024) -> dict:
        """
        Validate file before processing.
        
        Args:
            file_path: Path to the file
            max_size: Maximum allowed file size in bytes
            
        Returns:
            Validation result dictionary
        """
        try:
            if not os.path.exists(file_path):
                return {"valid": False, "error": "File does not exist"}

            file_size = os.path.getsize(file_path)
            if file_size > max_size:
                return {"valid": False, "error": f"File size exceeds maximum ({max_size} bytes)"}

            file_ext = Path(file_path).suffix.lower().strip(".")
            if file_ext not in self.supported_formats:
                return {"valid": False, "error": f"Unsupported file type: {file_ext}"}

            return {"valid": True, "file_size": file_size, "file_type": file_ext}

        except Exception as e:
            return {"valid": False, "error": str(e)}
