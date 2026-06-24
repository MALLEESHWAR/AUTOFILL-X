"""
CitizenAI OCR Engine
Supports EasyOCR and PaddleOCR for text extraction from documents.
Falls back gracefully between engines.
"""

import os
import io
import base64
from PIL import Image
import numpy as np


def _bbox_center_y(bbox) -> float:
    """Return the vertical center of an OCR bounding box."""
    try:
        return sum(point[1] for point in bbox) / len(bbox)
    except Exception:
        return 0.0


def _join_ocr_lines(blocks: list) -> str:
    """Preserve approximate line breaks from OCR blocks."""
    if not blocks:
        return ""

    sorted_blocks = sorted(blocks, key=lambda b: (_bbox_center_y(b.get("bbox", [])), b.get("bbox", [[0, 0]])[0][0]))
    line_heights = []
    for block in sorted_blocks:
        bbox = block.get("bbox", [])
        if len(bbox) >= 4:
            ys = [point[1] for point in bbox]
            line_heights.append(max(ys) - min(ys))
    line_threshold = max(10.0, (sum(line_heights) / len(line_heights)) * 0.65) if line_heights else 12.0

    lines = []
    current = []
    current_y = None

    for block in sorted_blocks:
        y = _bbox_center_y(block.get("bbox", []))
        if current_y is None or abs(y - current_y) <= line_threshold:
            current.append(block)
            current_y = y if current_y is None else (current_y + y) / 2
        else:
            current.sort(key=lambda b: b.get("bbox", [[0, 0]])[0][0])
            lines.append(" ".join(item["text"] for item in current))
            current = [block]
            current_y = y

    if current:
        current.sort(key=lambda b: b.get("bbox", [[0, 0]])[0][0])
        lines.append(" ".join(item["text"] for item in current))

    return "\n".join(line.strip() for line in lines if line.strip())


def extract_text_from_image(image_input, engine="easyocr", languages=None) -> dict:
    """
    Extract text from an image using OCR.
    
    Args:
        image_input: PIL Image, bytes, or file path
        engine: "easyocr" or "paddle"
        languages: list of language codes
    
    Returns:
        dict with 'text', 'confidence', 'blocks', 'engine'
    """
    if languages is None:
        languages = ["en"]

    # Convert input to PIL Image
    if isinstance(image_input, bytes):
        image = Image.open(io.BytesIO(image_input))
    elif isinstance(image_input, str) and os.path.exists(image_input):
        image = Image.open(image_input)
    elif hasattr(image_input, "read"):
        image = Image.open(image_input)
    else:
        image = image_input

    # Ensure RGB
    if image.mode != "RGB":
        image = image.convert("RGB")

    img_array = np.array(image)

    if engine == "easyocr":
        return _extract_easyocr(img_array, languages)
    elif engine == "paddle":
        return _extract_paddle(img_array)
    else:
        # Try EasyOCR first, then fallback
        try:
            return _extract_easyocr(img_array, languages)
        except Exception:
            return _extract_paddle(img_array)


def _extract_easyocr(img_array, languages=None) -> dict:
    """Extract text using EasyOCR."""
    try:
        import easyocr
        if languages is None:
            languages = ["en"]
        
        # Map language names to EasyOCR codes
        lang_map = {"en": "en", "ta": "ta", "hi": "hi", "te": "te"}
        ocr_langs = [lang_map.get(l, "en") for l in languages]
        
        reader = easyocr.Reader(ocr_langs, gpu=False, verbose=False)
        results = reader.readtext(img_array)
        
        blocks = []
        full_text_parts = []
        
        for (bbox, text, conf) in results:
            blocks.append({
                "text": text,
                "confidence": float(conf),
                "bbox": bbox
            })
            full_text_parts.append(text)
        
        full_text = _join_ocr_lines(blocks) or " ".join(full_text_parts)
        avg_conf = sum(b["confidence"] for b in blocks) / len(blocks) if blocks else 0
        
        return {
            "text": full_text,
            "confidence": avg_conf,
            "blocks": blocks,
            "engine": "easyocr"
        }
    except ImportError:
        return _fallback_mock_ocr("easyocr not installed")
    except Exception as e:
        return _fallback_mock_ocr(str(e))


def _extract_paddle(img_array) -> dict:
    """Extract text using PaddleOCR."""
    try:
        from paddleocr import PaddleOCR
        ocr = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)
        results = ocr.ocr(img_array, cls=True)
        
        blocks = []
        full_text_parts = []
        
        if results and results[0]:
            for line in results[0]:
                if line:
                    bbox, (text, conf) = line
                    blocks.append({
                        "text": text,
                        "confidence": float(conf),
                        "bbox": bbox
                    })
                    full_text_parts.append(text)
        
        full_text = _join_ocr_lines(blocks) or " ".join(full_text_parts)
        avg_conf = sum(b["confidence"] for b in blocks) / len(blocks) if blocks else 0
        
        return {
            "text": full_text,
            "confidence": avg_conf,
            "blocks": blocks,
            "engine": "paddleocr"
        }
    except ImportError:
        return _fallback_mock_ocr("paddleocr not installed")
    except Exception as e:
        return _fallback_mock_ocr(str(e))


def _fallback_mock_ocr(reason: str) -> dict:
    """Fallback when OCR libraries are not available."""
    return {
        "text": "",
        "confidence": 0.0,
        "blocks": [],
        "engine": f"fallback ({reason})"
    }


def extract_text_from_pdf(pdf_input) -> dict:
    """Extract text from PDF using pdfplumber."""
    try:
        import pdfplumber
        
        if hasattr(pdf_input, "read"):
            pdf_bytes = pdf_input.read()
            pdf_file = io.BytesIO(pdf_bytes)
        elif isinstance(pdf_input, bytes):
            pdf_file = io.BytesIO(pdf_input)
        else:
            pdf_file = pdf_input
        
        full_text = ""
        pages = []
        
        with pdfplumber.open(pdf_file) as pdf:
            for i, page in enumerate(pdf.pages):
                page_text = page.extract_text() or ""
                pages.append({"page": i + 1, "text": page_text})
                full_text += page_text + "\n"
        
        return {
            "text": full_text.strip(),
            "pages": pages,
            "engine": "pdfplumber"
        }
    except Exception as e:
        return {"text": "", "pages": [], "engine": f"pdfplumber_error: {e}"}


def preprocess_image_for_ocr(image: Image.Image) -> Image.Image:
    """Enhance image quality for better OCR results."""
    from PIL import ImageEnhance, ImageFilter, ImageOps

    image = ImageOps.exif_transpose(image)

    # Upscale small camera crops/screenshots; OCR is much happier above ~1200px.
    max_side = max(image.size)
    if max_side and max_side < 1400:
        scale = 1400 / max_side
        new_size = (int(image.width * scale), int(image.height * scale))
        image = image.resize(new_size, Image.Resampling.LANCZOS)
    
    # Convert to grayscale for better OCR
    if image.mode != "L":
        gray = image.convert("L")
    else:
        gray = image

    gray = ImageOps.autocontrast(gray)
    
    # Enhance contrast
    enhancer = ImageEnhance.Contrast(gray)
    enhanced = enhancer.enhance(2.0)
    
    # Sharpen
    sharpened = enhanced.filter(ImageFilter.SHARPEN)
    
    # Convert back to RGB for OCR compatibility
    return sharpened.convert("RGB")


def image_to_base64(image: Image.Image) -> str:
    """Convert PIL image to base64 string."""
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode()
