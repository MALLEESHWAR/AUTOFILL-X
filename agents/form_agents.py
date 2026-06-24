"""
Agents 3, 4, 5: Form Understanding, Form Mapping, and Missing Field Detection Agents
"""

import json
import os
from utils.llm_client import get_llm_response, extract_json_from_response, has_text_llm


FORM_MAPPING_PROMPT = """You are a form-filling AI. Map the extracted document entities to form fields.

Extracted Document Entities:
{entities_json}

Required Form Fields:
{form_fields_json}

Map available entity values to the form fields. Use the exact field IDs from the form.

Return ONLY valid JSON:
{{
  "field_id_1": "value from entities",
  "field_id_2": "value from entities",
  ...
}}

Rules:
- Only include fields where you found values
- "name" in form = "name" in entities
- "dob" = date of birth
- "father_name" = father's name
- Skip fields where no matching entity exists
- Do not invent values
"""


class FormUnderstandingAgent:
    """Agent 3: Reads and understands form schema."""
    
    def __init__(self):
        self.name = "Form Understanding Agent"
        self.forms_dir = os.path.join(os.path.dirname(__file__), "..", "forms")
    
    def load_form(self, form_id: str) -> dict:
        """Load form configuration from JSON file."""
        form_file = os.path.join(self.forms_dir, f"{form_id}.json")
        
        if not os.path.exists(form_file):
            raise FileNotFoundError(f"Form configuration not found: {form_id}")
        
        with open(form_file, "r") as f:
            return json.load(f)
    
    def list_available_forms(self) -> list:
        """List all available form configurations."""
        forms = []
        if not os.path.exists(self.forms_dir):
            return forms
        
        for filename in os.listdir(self.forms_dir):
            if filename.endswith(".json"):
                form_id = filename.replace(".json", "")
                try:
                    form = self.load_form(form_id)
                    forms.append({
                        "id": form_id,
                        "name": form.get("form_name", form_id),
                        "description": form.get("description", ""),
                        "field_count": len(form.get("required_fields", []))
                    })
                except Exception:
                    pass
        return forms
    
    def get_required_fields(self, form_config: dict) -> list:
        """Get list of required field IDs."""
        return [f["id"] for f in form_config.get("required_fields", []) if f.get("required", True)]
    
    def get_field_info(self, form_config: dict, field_id: str) -> dict:
        """Get information about a specific field."""
        for field in form_config.get("required_fields", []):
            if field["id"] == field_id:
                return field
        return {}
    
    def get_voice_question(self, form_config: dict, field_id: str, language: str = "en") -> str:
        """Get the voice question for a missing field."""
        questions = form_config.get("voice_questions", {})
        default_question = questions.get(field_id, f"Please provide your {field_id.replace('_', ' ')}.")
        
        # Translate if needed
        if language != "en" and has_text_llm():
            return self._translate_question(default_question, language)
        
        return default_question
    
    def _translate_question(self, question: str, language: str) -> str:
        """Translate question to target language."""
        lang_names = {"ta": "Tamil", "hi": "Hindi", "te": "Telugu"}
        lang_name = lang_names.get(language, "English")
        
        prompt = f"Translate this question to {lang_name}. Return ONLY the translation:\n{question}"
        try:
            return get_llm_response(prompt)
        except Exception:
            return question


class FormMappingAgent:
    """Agent 4: Maps extracted entities to form fields."""
    
    def __init__(self):
        self.name = "Form Mapping Agent"
        
        # Direct field mappings (entity key -> form field key)
        self.field_aliases = {
            "name": ["name", "full_name", "applicant_name"],
            "father_name": ["father_name", "fathers_name", "parent_name"],
            "mother_name": ["mother_name", "mothers_name"],
            "dob": ["dob", "date_of_birth", "birth_date"],
            "gender": ["gender", "sex"],
            "address": ["address", "residential_address", "home_address"],
            "district": ["district"],
            "state": ["state"],
            "pin_code": ["pin_code", "pincode", "postal_code"],
            "mobile_number": ["mobile_number", "phone", "contact"],
            "aadhaar_number": ["aadhaar_number", "aadhaar"],
            "pan_number": ["pan_number", "pan"],
        }
    
    def map_entities_to_form(self, entities: dict, form_config: dict) -> dict:
        """
        Map extracted entities to form fields.
        
        Returns:
            dict mapping field_id -> value (only fields that were mapped)
        """
        print(f"[{self.name}] Mapping entities to form fields")
        
        form_fields = {f["id"] for f in form_config.get("required_fields", [])}
        mapped = {}
        
        # Direct mapping first
        for entity_key, entity_value in entities.items():
            if entity_value is None:
                continue
            
            # Direct match
            if entity_key in form_fields:
                mapped[entity_key] = entity_value
                continue
            
            # Alias match
            for canonical, aliases in self.field_aliases.items():
                if entity_key in aliases and canonical in form_fields:
                    mapped[canonical] = entity_value
                    break
        
        # Use LLM for complex mappings if available
        if has_text_llm() and entities:
            llm_mapped = self._llm_map(entities, form_config)
            # Merge: direct mappings take priority
            for k, v in llm_mapped.items():
                if k not in mapped and k in form_fields and v:
                    mapped[k] = v
        
        print(f"[{self.name}] Mapped {len(mapped)} fields: {list(mapped.keys())}")
        return mapped
    
    def _llm_map(self, entities: dict, form_config: dict) -> dict:
        """Use LLM to intelligently map entities to form fields."""
        try:
            form_fields = [
                {"id": f["id"], "label": f["label"], "type": f["type"]}
                for f in form_config.get("required_fields", [])
            ]
            
            prompt = FORM_MAPPING_PROMPT.format(
                entities_json=json.dumps(entities, indent=2),
                form_fields_json=json.dumps(form_fields, indent=2)
            )
            
            response = get_llm_response(prompt)
            return extract_json_from_response(response) or {}
        except Exception as e:
            print(f"LLM mapping error: {e}")
            return {}


class MissingFieldDetectionAgent:
    """Agent 5: Identifies unfilled required form fields."""
    
    def __init__(self):
        self.name = "Missing Field Detection Agent"
    
    def find_missing_fields(self, form_config: dict, filled_data: dict) -> list:
        """
        Find fields that are required but not yet filled.
        
        Returns:
            List of field configs that are missing
        """
        missing = []
        
        for field in form_config.get("required_fields", []):
            field_id = field["id"]
            is_required = field.get("required", True)
            
            if not is_required:
                continue
            
            value = filled_data.get(field_id)
            if value is None or str(value).strip() == "" or str(value).lower() == "null":
                missing.append(field)
        
        print(f"[{self.name}] Missing fields: {[f['id'] for f in missing]}")
        return missing
    
    def get_voice_collectible_fields(self, missing_fields: list, form_config: dict) -> list:
        """Filter missing fields that should be collected via voice."""
        voice_collectible = []
        
        for field in missing_fields:
            field_source = field.get("source", "voice")
            if field_source == "voice":
                voice_collectible.append(field)
        
        return voice_collectible
    
    def get_completion_percentage(self, form_config: dict, filled_data: dict) -> float:
        """Calculate form completion percentage."""
        required_fields = [f for f in form_config.get("required_fields", []) if f.get("required", True)]
        if not required_fields:
            return 100.0
        
        filled_count = sum(
            1 for f in required_fields
            if filled_data.get(f["id"]) and str(filled_data.get(f["id"])).strip() not in ("", "null", "None")
        )
        
        return (filled_count / len(required_fields)) * 100
    
    def generate_summary(self, form_config: dict, filled_data: dict, missing_fields: list) -> str:
        """Generate a human-readable summary of what was found and what's missing."""
        found = []
        for field in form_config.get("required_fields", []):
            if field["id"] in filled_data and filled_data[field["id"]]:
                found.append(field["label"])
        
        missing_labels = [f["label"] for f in missing_fields]
        
        summary = ""
        if found:
            summary += f"✅ I found: {', '.join(found)}. "
        if missing_labels:
            summary += f"❓ I still need: {', '.join(missing_labels)}."
        
        return summary
