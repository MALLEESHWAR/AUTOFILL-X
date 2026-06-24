"""
CitizenAI LLM Client
Unified interface for Gemini, Groq, and OpenAI APIs.
"""

import os
import json
import re
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")
except ImportError:
    pass


def has_text_llm() -> bool:
    """Return True when any text LLM API key is configured."""
    return bool(
        os.getenv("GROQ_API_KEY")
        or os.getenv("GEMINI_API_KEY")
        or os.getenv("OPENAI_API_KEY")
    )


def get_llm_response(prompt: str, system_prompt: str = None, model: str = None) -> str:
    """
    Get a response from an LLM.
    
    Args:
        prompt: User prompt
        system_prompt: Optional system instruction
        model: "groq", "gemini", or "openai". Auto-selects when omitted.
    
    Returns:
        Response text string
    """
    if model == "groq" or (model is None and os.getenv("GROQ_API_KEY")):
        return _call_groq(prompt, system_prompt)
    elif model == "gemini" or (model is None and os.getenv("GEMINI_API_KEY")):
        return _call_gemini(prompt, system_prompt)
    elif model == "openai" or (model is None and os.getenv("OPENAI_API_KEY")):
        return _call_openai(prompt, system_prompt)
    else:
        return _mock_llm_response(prompt)


def _call_gemini(prompt: str, system_prompt: str = None) -> str:
    """Call Google Gemini API using new google-genai library first."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key.strip() == "":
        print("[LLM] No API key configured. Using smart extraction fallback.")
        return _mock_llm_response(prompt)
    
    # Try new google-genai library first
    try:
        try:
            import google.genai as genai
            
            client = genai.Client(api_key=api_key)
            
            full_prompt = prompt
            if system_prompt:
                full_prompt = f"{system_prompt}\n\n{prompt}"
            
            response = client.models.generate_content(
                model="gemini-2.0-flash",
                contents=full_prompt
            )
            print("[LLM] Connected via google-genai (gemini-2.0-flash)")
            return response.text
        except ImportError:
            pass  # Fall back to deprecated library
        except Exception as genai_error:
            print(f"[LLM] google-genai error: {str(genai_error)[:100]}")
    except Exception:
        pass
    
    # Fall back to deprecated google.generativeai library
    try:
        import google.generativeai as genai
        
        genai.configure(api_key=api_key)
        
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n{prompt}"
        
        # Try multiple models in order of preference
        models_to_try = ["gemini-2.0-flash", "gemini-1.5-flash", "gemini-1.5-pro", "gemini-pro"]
        
        for model_name in models_to_try:
            try:
                model = genai.GenerativeModel(model_name)
                response = model.generate_content(full_prompt)
                print(f"[LLM] Connected via google.generativeai ({model_name})")
                return response.text
            except Exception:
                continue
    except Exception as e:
        print(f"[LLM] Deprecated library error: {str(e)[:100]}")
    
    # If all models failed, use smart extraction
    print("[LLM] No Gemini models available. Using smart extraction fallback.")
    return _mock_llm_response(prompt)


def _call_groq(prompt: str, system_prompt: str = None) -> str:
    """Call Groq using its OpenAI-compatible chat completions API."""
    try:
        from openai import OpenAI

        client = OpenAI(
            api_key=os.getenv("GROQ_API_KEY"),
            base_url="https://api.groq.com/openai/v1",
        )
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = client.chat.completions.create(
            model=os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"),
            messages=messages,
            max_tokens=2000,
            temperature=0,
        )
        print("[LLM] Connected via Groq")
        return response.choices[0].message.content
    except Exception as e:
        print(f"Groq error: {e}")
        return _mock_llm_response(prompt)


def _call_openai(prompt: str, system_prompt: str = None) -> str:
    """Call OpenAI API."""
    try:
        from openai import OpenAI
        
        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            max_tokens=2000
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"OpenAI error: {e}")
        return _mock_llm_response(prompt)


def _mock_llm_response(prompt: str) -> str:
    """Mock response with intelligent fallback extraction from prompt text."""
    ocr_text = _extract_ocr_text_from_prompt(prompt)
    # Extract from prompt if it contains OCR data
    entities = {
        "name": None,
        "dob": None,
        "gender": None,
        "address": None,
        "district": None,
        "state": None,
        "pin_code": None,
        "aadhaar_number": None,
        "pan_number": None,
        "mobile_number": None,
        "document_type": "unknown"
    }
    
    prompt_lower = prompt.lower()
    ocr_lower = ocr_text.lower()
    
    # Extract patterns from prompt
    # Aadhaar: 12 digits
    aadhaar_match = re.search(r'\b(\d{4}[\s-]?\d{4}[\s-]?\d{4})\b', ocr_text)
    if aadhaar_match:
        entities["aadhaar_number"] = aadhaar_match.group(1).replace(" ", "").replace("-", "")
    
    # PAN: AAAAA9999A
    pan_match = re.search(r'\b([A-Z]{5}[0-9]{4}[A-Z])\b', ocr_text)
    if pan_match:
        entities["pan_number"] = pan_match.group(1)
    
    # PIN code: 6 digits
    pin_match = re.search(r'\b([1-9]\d{5})\b', ocr_text)
    if pin_match:
        entities["pin_code"] = pin_match.group(1)
    
    # Mobile: 10 digits starting with 6-9
    mobile_match = re.search(r'\b([6-9]\d{9})\b', ocr_text)
    if mobile_match:
        entities["mobile_number"] = mobile_match.group(1)
    
    # DOB patterns
    dob_match = re.search(r'(\d{1,2}[/-]\d{1,2}[/-]\d{4})', ocr_text)
    if dob_match:
        entities["dob"] = dob_match.group(1).replace("-", "/")
    
    # Gender
    if re.search(r'\bFemale\b|\bF\b', ocr_text, re.IGNORECASE):
        entities["gender"] = "Female"
    elif re.search(r'\bMale\b|\bM\b', ocr_text, re.IGNORECASE):
        entities["gender"] = "Male"
    
    # Name patterns (Name: ... or between labels)
    name_match = re.search(r'[Nn]ame[\s:]+([A-Za-z\s]+?)(?=[,\n]|$)', ocr_text)
    if name_match:
        entities["name"] = name_match.group(1).strip()
    
    # Address patterns
    addr_match = re.search(r'[Aa]ddress[\s:]+([^\n]+)', ocr_text)
    if addr_match:
        entities["address"] = addr_match.group(1).strip()
    
    # Document type detection
    if "aadhaar" in prompt_lower or "aadhar" in prompt_lower:
        entities["document_type"] = "aadhaar"
    elif "pan" in prompt_lower:
        entities["document_type"] = "pan"
    elif "voter" in prompt_lower:
        entities["document_type"] = "voter_id"
    elif "driving" in prompt_lower or "license" in prompt_lower:
        entities["document_type"] = "driving_license"
    elif "passport" in prompt_lower:
        entities["document_type"] = "passport"
    
    # Remove None values and return JSON
    clean_entities = {k: v for k, v in entities.items() if v is not None}
    return json.dumps(clean_entities)


def _extract_ocr_text_from_prompt(prompt: str) -> str:
    """Use only the document text portion of extraction prompts."""
    markers = ["OCR TEXT:", "OCR Text:"]
    for marker in markers:
        if marker in prompt:
            text = prompt.split(marker, 1)[1]
            for end_marker in ["Return ONLY", "Extract EVERY", "Rules:", "Document Type:"]:
                if end_marker in text:
                    text = text.split(end_marker, 1)[0]
            return text.strip()
    return prompt


def extract_json_from_response(text: str) -> dict:
    """Safely extract JSON from LLM response text."""
    # Try direct parse
    try:
        return json.loads(text)
    except Exception:
        pass
    
    # Try extracting from markdown code block
    pattern = r"```(?:json)?\s*([\s\S]*?)```"
    match = re.search(pattern, text)
    if match:
        try:
            return json.loads(match.group(1).strip())
        except Exception:
            pass
    
    # Try finding { ... } pattern
    brace_pattern = r"\{[\s\S]*\}"
    match = re.search(brace_pattern, text)
    if match:
        try:
            return json.loads(match.group(0))
        except Exception:
            pass
    
    return {}


def call_llm_with_image(image_base64: str, prompt: str, system_prompt: str = None) -> str:
    """Call LLM with image for vision-based extraction."""
    try:
        import google.generativeai as genai
        import base64
        
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            return _mock_llm_response(prompt)
        
        genai.configure(api_key=api_key)
        
        # Try 1.5-flash first (stable, widely available), fall back to pro
        try:
            model = genai.GenerativeModel("gemini-1.5-flash")
        except Exception:
            model = genai.GenerativeModel("gemini-pro-vision")
        
        # Create image part
        image_bytes = base64.b64decode(image_base64)
        image_part = {"mime_type": "image/png", "data": image_bytes}
        
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n{prompt}"
        
        response = model.generate_content([full_prompt, image_part])
        return response.text
    except Exception as e:
        print(f"Vision LLM error: {e}")
        return _mock_llm_response(prompt)
