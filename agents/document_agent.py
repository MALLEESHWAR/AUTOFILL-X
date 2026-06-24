"""
Agent 1: Document Understanding Agent
Handles OCR, document classification, and raw text extraction.
"""

import os
import io
import json
import re
from PIL import Image

from ocr.ocr_engine import (
    extract_text_from_image,
    extract_text_from_pdf,
    preprocess_image_for_ocr,
    image_to_base64
)
from utils.llm_client import call_llm_with_image, get_llm_response, extract_json_from_response


DOCUMENT_TYPES = ["aadhaar", "pan", "voter_id", "driving_license", "passport", "other"]

CLASSIFICATION_PROMPT = """You are a document classification AI. Given the OCR text from a document, identify the document type.

OCR Text:
{ocr_text}

Classify this document as one of: aadhaar, pan, voter_id, driving_license, passport, other

Respond with ONLY a JSON object like:
{{"document_type": "aadhaar", "confidence": 0.95, "reason": "Contains 12-digit Aadhaar number and UIDAI text"}}
"""

VISION_CLASSIFICATION_PROMPT = """You are a document understanding AI specialized in Indian government documents.

Analyze this document image and:
1. Identify the document type (Aadhaar Card, PAN Card, Voter ID, Driving License, Passport, or Other)
2. Extract ALL visible text information
3. Note the quality and readability of the document

Respond with ONLY a JSON object:
{
  "document_type": "aadhaar",
  "confidence": 0.95,
  "raw_text": "all visible text here",
  "quality": "good/fair/poor",
  "notes": "any special observations"
}
"""


class DocumentUnderstandingAgent:
    """Agent responsible for OCR and document classification."""
    
    def __init__(self, ocr_engine: str = "easyocr"):
        self.ocr_engine = ocr_engine
        self.name = "Document Understanding Agent"
    
    def process_document(self, file_input, filename: str = "") -> dict:
        """
        Main entry point: process any uploaded document.
        
        Returns:
            dict with document_type, raw_text, ocr_result, image_base64
        """
        print(f"[{self.name}] Processing document: {filename}")
        
        file_ext = filename.lower().split(".")[-1] if "." in filename else ""
        
        if file_ext == "pdf":
            return self._process_pdf(file_input, filename)
        elif file_ext in ["png", "jpg", "jpeg", "webp"]:
            return self._process_image(file_input, filename)
        else:
            # Try as image first
            try:
                return self._process_image(file_input, filename)
            except Exception:
                return self._process_pdf(file_input, filename)
    
    def _process_image(self, file_input, filename: str) -> dict:
        """Process image document."""
        # Load image
        if hasattr(file_input, "read"):
            img_bytes = file_input.read()
            image = Image.open(io.BytesIO(img_bytes))
        elif isinstance(file_input, bytes):
            img_bytes = file_input
            image = Image.open(io.BytesIO(img_bytes))
        else:
            image = file_input
            img_bytes = None
        
        # Preprocess for better OCR
        enhanced_image = preprocess_image_for_ocr(image)
        
        # Run OCR
        ocr_result = extract_text_from_image(enhanced_image, engine=self.ocr_engine)
        original_ocr_result = extract_text_from_image(image, engine=self.ocr_engine)
        if self._ocr_score(original_ocr_result) > self._ocr_score(ocr_result):
            ocr_result = original_ocr_result
        raw_text = ocr_result.get("text", "")
        
        # Convert to base64 for vision LLM
        image_b64 = image_to_base64(image)
        
        # Classify document type
        doc_type = self._classify_document(raw_text, image_b64)
        
        print(f"[{self.name}] Detected document type: {doc_type}")
        
        return {
            "document_type": doc_type,
            "raw_text": raw_text,
            "ocr_result": ocr_result,
            "image_base64": image_b64,
            "filename": filename,
            "file_type": "image"
        }
    
    def _process_pdf(self, file_input, filename: str) -> dict:
        """Process PDF document."""
        if hasattr(file_input, "read"):
            pdf_bytes = file_input.read()
        else:
            pdf_bytes = file_input
        
        pdf_result = extract_text_from_pdf(io.BytesIO(pdf_bytes))
        raw_text = pdf_result.get("text", "")
        
        # Classify based on text
        doc_type = self._classify_document(raw_text)
        
        print(f"[{self.name}] Detected document type: {doc_type}")
        
        return {
            "document_type": doc_type,
            "raw_text": raw_text,
            "ocr_result": pdf_result,
            "image_base64": None,
            "filename": filename,
            "file_type": "pdf"
        }
    
    def _classify_document(self, ocr_text: str, image_b64: str = None) -> str:
        """Use LLM to classify document type."""
        
        # First try keyword-based classification (fast)
        text_lower = ocr_text.lower()
        
        if any(k in text_lower for k in ["aadhaar", "aadhar", "uid", "uidai", "unique identification"]):
            return "aadhaar"
        elif re.search(r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b', ocr_text) and any(
            k in text_lower for k in ["government of india", "dob", "date of birth", "male", "female"]
        ):
            return "aadhaar"
        elif any(k in text_lower for k in ["permanent account number", "income tax"]):
            return "pan"
        elif any(k in text_lower for k in ["voter", "election commission", "epic"]):
            return "voter_id"
        elif any(k in text_lower for k in ["driving licence", "motor vehicle", "dl no"]):
            return "driving_license"
        elif any(k in text_lower for k in ["passport", "republic of india", "immigration"]):
            return "passport"
        
        # Use LLM for uncertain cases
        if image_b64 and os.getenv("GEMINI_API_KEY"):
            response = call_llm_with_image(image_b64, VISION_CLASSIFICATION_PROMPT)
            data = extract_json_from_response(response)
            return data.get("document_type", "other")
        
        if ocr_text:
            prompt = CLASSIFICATION_PROMPT.format(ocr_text=ocr_text[:500])
            response = get_llm_response(prompt)
            data = extract_json_from_response(response)
            return data.get("document_type", "other")
        
        return "other"

    def _ocr_score(self, result: dict) -> float:
        """Score OCR results so image preprocessing can fall back when it hurts."""
        text = result.get("text", "")
        confidence = result.get("confidence", 0) or 0
        blocks = result.get("blocks", []) or []
        return len(text.strip()) + (confidence * 50) + (len(blocks) * 2)
