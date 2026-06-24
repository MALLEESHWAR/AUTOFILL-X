"""
Agent 7: Validation Agent
Verifies field correctness, detects invalid data, and suggests corrections.
"""

import re
import json
from utils.llm_client import get_llm_response, extract_json_from_response, has_text_llm


VALIDATION_PROMPT = """You are a data validation expert for Indian government forms.

Validate these form field values and identify any issues:

Form Data:
{form_data_json}

Validation Rules:
{rules_json}

Return ONLY valid JSON:
{{
  "is_valid": true/false,
  "field_errors": {{
    "field_id": "error message"
  }},
  "field_warnings": {{
    "field_id": "warning message"
  }},
  "suggestions": {{
    "field_id": "suggested correction"
  }},
  "overall_message": "summary of validation result"
}}
"""


class ValidationAgent:
    """Agent 7: Validates form data for correctness."""
    
    def __init__(self):
        self.name = "Validation Agent"
    
    def validate(self, form_data: dict, form_config: dict) -> dict:
        """
        Validate all form fields.
        
        Returns:
            dict with 'is_valid', 'errors', 'warnings', 'suggestions'
        """
        print(f"[{self.name}] Validating form data")
        
        errors = {}
        warnings = {}
        suggestions = {}
        
        validation_rules = form_config.get("validation_rules", {})
        
        for field_config in form_config.get("required_fields", []):
            field_id = field_config["id"]
            value = form_data.get(field_id)
            
            # Check required fields
            if field_config.get("required", True) and (not value or str(value).strip() == ""):
                errors[field_id] = f"{field_config['label']} is required"
                continue
            
            if not value:
                continue
            
            # Apply validation rules
            rules = validation_rules.get(field_id, {})
            error = self._apply_rules(field_id, str(value), rules, field_config)
            
            if error:
                errors[field_id] = error
        
        # Run built-in validators
        built_in_results = self._run_built_in_validators(form_data)
        errors.update(built_in_results.get("errors", {}))
        warnings.update(built_in_results.get("warnings", {}))
        suggestions.update(built_in_results.get("suggestions", {}))
        
        # Use LLM for additional validation if API available
        if not errors and form_data:
            llm_result = self._llm_validate(form_data, form_config)
            warnings.update(llm_result.get("field_warnings", {}))
        
        is_valid = len(errors) == 0
        print(f"[{self.name}] Valid: {is_valid}, Errors: {list(errors.keys())}")
        
        return {
            "is_valid": is_valid,
            "errors": errors,
            "warnings": warnings,
            "suggestions": suggestions,
            "field_count": len(form_data),
            "error_count": len(errors)
        }
    
    def _apply_rules(self, field_id: str, value: str, rules: dict, field_config: dict) -> str:
        """Apply validation rules to a field value."""
        # Pattern validation
        if "pattern" in rules:
            pattern = rules["pattern"]
            if not re.match(pattern, value):
                return rules.get("message", f"Invalid format for {field_id}")
        
        # Numeric range validation
        if field_config.get("type") == "number":
            try:
                num_val = float(value)
                if "min" in rules and num_val < rules["min"]:
                    return rules.get("message", f"Value must be at least {rules['min']}")
                if "max" in rules and num_val > rules["max"]:
                    return rules.get("message", f"Value must be at most {rules['max']}")
            except ValueError:
                return f"{field_id} must be a number"
        
        return None
    
    def _run_built_in_validators(self, form_data: dict) -> dict:
        """Run built-in validation logic."""
        errors = {}
        warnings = {}
        suggestions = {}
        
        # Aadhaar validation
        aadhaar = form_data.get("aadhaar_number", "")
        if aadhaar:
            clean_aadhaar = re.sub(r'[^0-9]', '', str(aadhaar))
            if len(clean_aadhaar) != 12:
                errors["aadhaar_number"] = f"Aadhaar must be exactly 12 digits (found {len(clean_aadhaar)})"
            elif not self._validate_aadhaar_verhoeff(clean_aadhaar):
                warnings["aadhaar_number"] = "Aadhaar checksum may be invalid. Please verify."
        
        # PAN validation
        pan = form_data.get("pan_number", "")
        if pan:
            pan_clean = pan.upper().replace(" ", "")
            if not re.match(r'^[A-Z]{5}[0-9]{4}[A-Z]$', pan_clean):
                errors["pan_number"] = "PAN must be in format AAAAA9999A"
            else:
                suggestions["pan_number"] = pan_clean
        
        # Mobile validation
        mobile = form_data.get("mobile_number", "")
        if mobile:
            mobile_clean = re.sub(r'[^0-9]', '', str(mobile))
            if len(mobile_clean) != 10:
                errors["mobile_number"] = "Mobile number must be exactly 10 digits"
            elif not re.match(r'^[6-9]', mobile_clean):
                errors["mobile_number"] = "Mobile number must start with 6, 7, 8, or 9"
        
        # PIN code validation
        pin = form_data.get("pin_code", "")
        if pin:
            pin_clean = re.sub(r'[^0-9]', '', str(pin))
            if len(pin_clean) != 6:
                errors["pin_code"] = "PIN code must be exactly 6 digits"
            elif pin_clean.startswith("0"):
                errors["pin_code"] = "PIN code cannot start with 0"
        
        # DOB validation
        dob = form_data.get("dob", "")
        if dob:
            if not re.match(r'^\d{2}/\d{2}/\d{4}$', str(dob)):
                warnings["dob"] = "Date format should be DD/MM/YYYY"
        
        return {"errors": errors, "warnings": warnings, "suggestions": suggestions}
    
    def _validate_aadhaar_verhoeff(self, aadhaar: str) -> bool:
        """Validate Aadhaar using Verhoeff algorithm."""
        try:
            multiplication_table = [
                [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
                [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
                [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
                [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
                [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
                [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
                [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
                [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
                [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
                [9, 8, 7, 6, 5, 4, 3, 2, 1, 0]
            ]
            permutation_table = [
                [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
                [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
                [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
                [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
                [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
                [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
                [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
                [7, 0, 4, 6, 9, 1, 3, 2, 5, 8]
            ]
            
            c = 0
            for i, digit in enumerate(reversed(aadhaar)):
                c = multiplication_table[c][permutation_table[i % 8][int(digit)]]
            
            return c == 0
        except Exception:
            return True  # If validation fails, assume valid
    
    def _llm_validate(self, form_data: dict, form_config: dict) -> dict:
        """Use LLM for additional semantic validation."""
        try:
            if not has_text_llm():
                return {}
            
            rules = form_config.get("validation_rules", {})
            prompt = VALIDATION_PROMPT.format(
                form_data_json=json.dumps(form_data, indent=2),
                rules_json=json.dumps(rules, indent=2)
            )
            
            response = get_llm_response(prompt)
            return extract_json_from_response(response) or {}
        except Exception:
            return {}
    
    def get_validation_report(self, validation_result: dict) -> str:
        """Generate a human-readable validation report."""
        if validation_result["is_valid"]:
            return "✅ All fields validated successfully! Your form data is complete and correct."
        
        report = f"⚠️ Found {validation_result['error_count']} issue(s) in your form:\n\n"
        
        for field, error in validation_result.get("errors", {}).items():
            report += f"❌ {field.replace('_', ' ').title()}: {error}\n"
        
        for field, warning in validation_result.get("warnings", {}).items():
            report += f"⚠️ {field.replace('_', ' ').title()}: {warning}\n"
        
        return report
