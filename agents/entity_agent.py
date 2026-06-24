"""
Agent 2: Entity Extraction Agent
Extracts structured information from OCR text using LLM.
"""

import json
import re
import os
from utils.llm_client import get_llm_response, call_llm_with_image, extract_json_from_response


AADHAAR_EXTRACTION_PROMPT = """You are an expert entity extraction AI for Indian government documents.

Extract information from this Aadhaar Card OCR text:

OCR TEXT:
{ocr_text}

Extract EVERY piece of information you can find. Return ONLY a valid JSON object with these fields (use null for missing fields):

{{
  "document_type": "aadhaar",
  "name": "full name as on card",
  "dob": "DD/MM/YYYY format",
  "gender": "Male or Female or Other",
  "aadhaar_number": "12 digit number without spaces",
  "address": "complete address",
  "district": "district name",
  "state": "state name",
  "pin_code": "6 digit pin code",
  "father_name": null,
  "mother_name": null,
  "mobile_number": null
}}

Rules:
- Aadhaar numbers are 12 digits (remove spaces)
- DOB format: DD/MM/YYYY
- Extract the complete address including house number, street, city
- If you see "S/O" it means Son Of (father's name)
- If you see "D/O" it means Daughter Of (father's name)
- Gender might be written as M/F or Male/Female
"""

PAN_EXTRACTION_PROMPT = """Extract information from this PAN Card OCR text:

OCR TEXT:
{ocr_text}

Return ONLY valid JSON:
{{
  "document_type": "pan",
  "name": "name as on PAN card",
  "father_name": "father's name",
  "dob": "DD/MM/YYYY",
  "pan_number": "10 character alphanumeric PAN number",
  "gender": null,
  "address": null
}}
"""

VOTER_ID_EXTRACTION_PROMPT = """Extract information from this Voter ID OCR text:

OCR TEXT:
{ocr_text}

Return ONLY valid JSON:
{{
  "document_type": "voter_id",
  "name": "voter name",
  "father_name": "father's/husband's name",
  "dob": "DD/MM/YYYY",
  "gender": "Male or Female",
  "address": "address",
  "district": "district",
  "state": "state",
  "voter_id_number": "EPIC number"
}}
"""

GENERIC_EXTRACTION_PROMPT = """Extract all personal information from this government document text:

OCR TEXT:
{ocr_text}

Document Type: {document_type}

Return ONLY valid JSON with all extractable fields:
{{
  "document_type": "{document_type}",
  "name": null,
  "father_name": null,
  "mother_name": null,
  "dob": null,
  "gender": null,
  "address": null,
  "district": null,
  "state": null,
  "pin_code": null,
  "mobile_number": null,
  "aadhaar_number": null,
  "pan_number": null
}}

Extract only what is clearly present. Use null for missing fields.
"""

VISION_EXTRACTION_PROMPT = """You are an expert at reading Indian government documents.

Look at this document image carefully and extract ALL personal information.

Return ONLY valid JSON:
{{
  "document_type": "type of document",
  "name": "full name",
  "father_name": "father's name if visible",
  "mother_name": "mother's name if visible",
  "dob": "date of birth DD/MM/YYYY",
  "gender": "Male/Female/Other",
  "address": "complete address",
  "district": "district name",
  "state": "state name",
  "pin_code": "PIN code",
  "aadhaar_number": "12 digit aadhaar if visible",
  "pan_number": "PAN number if visible",
  "mobile_number": "mobile number if visible"
}}

Use null for any field not visible in the document.
"""


class EntityExtractionAgent:
    """Agent that extracts structured entities from document text/images."""
    
    def __init__(self):
        self.name = "Entity Extraction Agent"
    
    def extract(self, ocr_text: str, document_type: str, image_b64: str = None) -> dict:
        """
        Extract entities from document.
        
        Returns:
            dict of extracted entities
        """
        print(f"[{self.name}] Extracting entities from {document_type}")
        
        # Use Gemini vision model if image available and API key set
        if image_b64 and os.getenv("GEMINI_API_KEY"):
            try:
                response = call_llm_with_image(image_b64, VISION_EXTRACTION_PROMPT)
                entities = extract_json_from_response(response)
                if entities:
                    fallback = self._regex_fallback(ocr_text, entities.get("document_type") or document_type)
                    entities = self._merge_missing(entities, fallback)
                    entities = self._clean_entities(entities)
                    print(f"[{self.name}] Vision extraction found: {list(k for k, v in entities.items() if v)}")
                    return entities
            except Exception as e:
                print(f"Vision extraction failed: {e}, falling back to text")
        
        # Text-based extraction
        prompt = self._get_prompt(document_type, ocr_text)
        response = get_llm_response(prompt)
        entities = extract_json_from_response(response)
        
        if not entities:
            entities = self._regex_fallback(ocr_text, document_type)
        else:
            fallback = self._regex_fallback(ocr_text, entities.get("document_type") or document_type)
            entities = self._merge_missing(entities, fallback)
        
        entities = self._clean_entities(entities)
        print(f"[{self.name}] Text extraction found: {list(k for k, v in entities.items() if v)}")
        return entities
    
    def _get_prompt(self, document_type: str, ocr_text: str) -> str:
        """Select the appropriate extraction prompt."""
        prompts = {
            "aadhaar": AADHAAR_EXTRACTION_PROMPT,
            "pan": PAN_EXTRACTION_PROMPT,
            "voter_id": VOTER_ID_EXTRACTION_PROMPT,
        }
        
        template = prompts.get(document_type, GENERIC_EXTRACTION_PROMPT)
        return template.format(ocr_text=ocr_text[:2000], document_type=document_type)
    
    def _regex_fallback(self, text: str, document_type: str) -> dict:
        """Rule-based extraction as fallback - IMPROVED with more patterns."""
        entities = {"document_type": document_type}
        text_lower = text.lower()
        
        # Aadhaar number: 12 digits (with common OCR separators/noise between digits)
        aadhaar_match = re.search(r'\b(\d{4}[\s-]?\d{4}[\s-]?\d{4})\b', text)
        if aadhaar_match:
            entities["aadhaar_number"] = aadhaar_match.group(1).replace(" ", "").replace("-", "")
        else:
            # Try alternative: any 12-digit sequence, allowing light OCR noise between digits
            aadhaar_alt = re.search(r'(?<!\d)(\d(?:[^\d\n]{0,3}\d){11})(?!\d)', text)
            if aadhaar_alt:
                aadhaar_digits = re.sub(r'[^0-9]', '', aadhaar_alt.group(1))
                if len(aadhaar_digits) == 12:
                    entities["aadhaar_number"] = aadhaar_digits
        
        # PAN number: AAAAA9999A format
        pan_match = re.search(r'\b([A-Z]{5}[0-9]{4}[A-Z])\b', text)
        if pan_match:
            entities["pan_number"] = pan_match.group(1)
        
        # PIN code: 6 digits starting with non-zero
        pin_match = re.search(r'\b([1-9]\d{5})\b', text)
        if pin_match:
            entities["pin_code"] = pin_match.group(1)
        
        # Mobile number: 10 digits starting with 6-9
        mobile_match = re.search(r'\b([6-9]\d{9})\b', text)
        if mobile_match:
            entities["mobile_number"] = mobile_match.group(1)
        
        # Date of birth patterns - IMPROVED
        dob_patterns = [
            r'(?:DOB|D\.O\.B|Date of Birth)[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{4})',
            r'(?:D\.O\.B|DOB)[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{4})',
            r'[Dd]ate of [Bb]irth[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{4})',
            r'\b(\d{1,2}[/-]\d{1,2}[/-]\d{4})\b',  # General date pattern
        ]
        for pattern in dob_patterns:
            dob_match = re.search(pattern, text, re.IGNORECASE)
            if dob_match:
                dob_str = dob_match.group(1).replace("-", "/")
                # Normalize to DD/MM/YYYY
                parts = dob_str.split("/")
                if len(parts) == 3:
                    d, m, y = parts
                    if len(d) == 1: d = "0" + d
                    if len(m) == 1: m = "0" + m
                    entities["dob"] = f"{d}/{m}/{y}"
                else:
                    entities["dob"] = dob_str
                break
        
        # Gender - IMPROVED
        if re.search(r'\b(Male|M\b|M/|/M)\b', text, re.IGNORECASE):
            entities["gender"] = "Male"
        elif re.search(r'\b(Female|F\b|F/|/F)\b', text, re.IGNORECASE):
            entities["gender"] = "Female"
        
        # Name patterns - IMPROVED - look for name BEFORE "S/O:" (more reliable for Aadhaar)
        name_match = re.search(r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s+S/O:', text)
        if not name_match:
            # Fallback: look for label-based name
            name_match = re.search(r'(?:Name|NAME)[:\s]+([A-Za-z\s]+?)(?:[\n,]|$)', text)
        if not name_match and document_type == "aadhaar":
            inferred_name = self._infer_aadhaar_name_from_lines(text)
            if inferred_name:
                entities["name"] = inferred_name
        
        if name_match:
            name = name_match.group(1).strip()
            if len(name) > 2 and len(name) < 100:
                entities["name"] = name
        
        # Father/Mother name patterns
        father_match = re.search(r'(?:Father|F\.O\.|S/O)[:\s]+([A-Za-z\s]+?)(?:[\n,]|$)', text, re.IGNORECASE)
        if father_match:
            father_name = father_match.group(1).strip()
            if len(father_name) > 2:
                entities["father_name"] = father_name
        
        mother_match = re.search(r'(?:Mother|M\.O\.|D/O)[:\s]+([A-Za-z\s]+?)(?:[\n,]|$)', text, re.IGNORECASE)
        if mother_match:
            mother_name = mother_match.group(1).strip()
            if len(mother_name) > 2:
                entities["mother_name"] = mother_name
        
        # Address patterns - IMPROVED - look for patterns with state/district names first
        addr_patterns = [
            r'(\d{2,}\s+[\w\s]+?(?:Erode|Tamil\s+Nadu|Kerala|Karnataka|Maharashtra|Delhi|Rajasthan|Gujarat|Punjab|Haryana|Uttar\s+Pradesh|Madhya\s+Pradesh|Andhra\s+Pradesh|Telangana|Bangalore|Hyderabad)[^0-9]*)',
            r'(?:Address|ADDRESS)[:\s]+([^\n]+)',
            r'(?:Residential Address)[:\s]+([^\n]+)',
            r'(?:Postal Address)[:\s]+([^\n]+)',
        ]
        for pattern in addr_patterns:
            addr_match = re.search(pattern, text, re.IGNORECASE)
            if addr_match:
                addr = addr_match.group(1).strip()
                if len(addr) > 5:
                    entities["address"] = addr
                    break
        
        # District patterns
        district_match = re.search(r'(?:District|DISTRICT)[:\s]+([A-Za-z\s]+?)(?:[\n,]|$)', text, re.IGNORECASE)
        if district_match:
            entities["district"] = district_match.group(1).strip()
        
        # State patterns
        state_match = re.search(r'(?:State|STATE)[:\s]+([A-Za-z\s]+?)(?:[\n,]|$)', text, re.IGNORECASE)
        if state_match:
            entities["state"] = state_match.group(1).strip()
        
        # Occupation
        occu_match = re.search(r'(?:Occupation|OCCUPATION)[:\s]+([A-Za-z\s]+?)(?:[\n,]|$)', text, re.IGNORECASE)
        if occu_match:
            entities["occupation"] = occu_match.group(1).strip()
        
        # Annual income  
        income_patterns = [
            r'(?:Annual Income|Income|INCOME)[:\s]+(?:Rs\.?|₹)?\s*([0-9,]+(?:\.\d{2})?)',
            r'(?:Annual Income|Income)[:\s]+([A-Za-z\s]+\d+(?:,?\d+)*)',
        ]
        for pattern in income_patterns:
            income_match = re.search(pattern, text, re.IGNORECASE)
            if income_match:
                income_str = income_match.group(1).strip()
                entities["annual_income"] = self._parse_income(income_str)
                break
        
        return entities

    def _merge_missing(self, primary: dict, fallback: dict) -> dict:
        """Keep primary values and use fallback only for missing/null fields."""
        merged = dict(primary or {})
        for key, value in (fallback or {}).items():
            if key not in merged or merged[key] in (None, "", "null"):
                merged[key] = value
        return merged

    def _infer_aadhaar_name_from_lines(self, text: str) -> str:
        """Infer the printed name from Aadhaar OCR lines when no label is present."""
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        stop_words = (
            "aadhaar", "aadhar", "government", "india", "uidai", "unique",
            "identification", "authority", "dob", "date of birth", "male",
            "female", "address", "vid", "year of birth"
        )

        for i, line in enumerate(lines):
            line_lower = line.lower()
            if any(token in line_lower for token in ["dob", "date of birth", "year of birth"]):
                candidates = lines[max(0, i - 3):i]
                for candidate in reversed(candidates):
                    cleaned = re.sub(r'[^A-Za-z .]', '', candidate).strip()
                    lowered = cleaned.lower()
                    if (
                        3 <= len(cleaned) <= 80
                        and re.search(r'[A-Za-z]', cleaned)
                        and not any(word in lowered for word in stop_words)
                    ):
                        return re.sub(r'\s+', ' ', cleaned)

        return ""
    
    def _clean_entities(self, entities: dict) -> dict:
        """Clean and normalize extracted entities."""
        if not entities:
            return {}
        
        cleaned = {}
        for key, value in entities.items():
            if value is None or value == "null" or value == "":
                cleaned[key] = None
                continue
            
            value = str(value).strip()
            
            # Clean Aadhaar
            if key == "aadhaar_number":
                value = re.sub(r'[^0-9]', '', value)
                if len(value) == 12:
                    cleaned[key] = value
                else:
                    cleaned[key] = None
                continue
            
            # Clean PIN code
            if key == "pin_code":
                pin_clean = re.sub(r'[^0-9]', '', value)
                cleaned[key] = pin_clean if len(pin_clean) == 6 else value
                continue
            
            # Clean mobile number
            if key == "mobile_number":
                mob_clean = re.sub(r'[^0-9]', '', value)
                if len(mob_clean) == 10:
                    cleaned[key] = mob_clean
                elif len(mob_clean) == 12 and mob_clean.startswith("91"):
                    cleaned[key] = mob_clean[2:]
                else:
                    cleaned[key] = value
                continue
            
            # Clean annual income (convert words to numbers)
            if key == "annual_income":
                cleaned[key] = self._parse_income(value)
                continue
            
            cleaned[key] = value
        
        return cleaned
    
    def _parse_income(self, income_str: str) -> str:
        """Convert income string like 'One lakh' to number."""
        income_str = income_str.lower().strip()
        
        # Already a number
        numeric_income = re.sub(r'[^0-9]', '', income_str)
        if re.match(r'^[\d,]+(?:\.\d{2})?$', income_str) and numeric_income:
            return numeric_income
        
        # Remove currency symbols
        income_str = re.sub(r'[₹rs\.rupees]', '', income_str).strip()
        
        # Word to number mapping
        words_to_num = {
            "lakh": 100000, "lac": 100000, "lakhs": 100000,
            "crore": 10000000, "crores": 10000000,
            "thousand": 1000, "hundreds": 100,
            "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
            "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
            "fifty": 50, "hundred": 100
        }
        
        parts = income_str.split()
        total = 0
        current = 0
        
        for part in parts:
            if part.isdigit():
                current = int(part)
            elif part in words_to_num:
                multiplier = words_to_num[part]
                if multiplier >= 1000:
                    total += (current or 1) * multiplier
                    current = 0
                else:
                    current *= multiplier
        
        total += current
        
        if total > 0:
            return str(total)
        
        # Try extracting just the number
        num_match = re.search(r'\d+', income_str)
        return num_match.group(0) if num_match else income_str
