"""
Agent 8: Form Completion Agent
Merges all collected information into a final, complete form dataset.
"""

import re
from utils.llm_client import get_llm_response, extract_json_from_response


class FormCompletionAgent:
    """Agent 8: Merges and finalizes all collected form data."""

    def __init__(self):
        self.name = "Form Completion Agent"

    def merge_and_finalize(self, form_config, document_data, voice_data, manual_data=None):
        """
        Merge data from all sources into a final form dataset.
        Priority: manual_data > voice_data > document_data
        """
        print(f"[{self.name}] Merging data from all sources")

        merged = {}
        for k, v in (document_data or {}).items():
            if v and str(v).strip() not in ("", "null", "None"):
                merged[k] = v
        for k, v in (voice_data or {}).items():
            if v and str(v).strip() not in ("", "null", "None"):
                merged[k] = v
        for k, v in (manual_data or {}).items():
            if v and str(v).strip() not in ("", "null", "None"):
                merged[k] = v

        cleaned = self._clean_data(merged, form_config)
        print(f"[{self.name}] Final form has {len(cleaned)} fields filled")
        return cleaned

    def _clean_data(self, data, form_config):
        cleaned = {}
        field_types = {
            f["id"]: f.get("type", "text")
            for f in form_config.get("required_fields", [])
        }

        for field_id, value in data.items():
            if value is None:
                continue
            value = str(value).strip()
            if value.lower() in ("null", "none", ""):
                continue

            if field_id in ("name", "father_name", "mother_name"):
                value = self._proper_case(value)
            elif field_id == "aadhaar_number":
                value = re.sub(r"[^0-9]", "", value)
            elif field_id == "mobile_number":
                value = re.sub(r"[^0-9]", "", value)
                if value.startswith("91") and len(value) == 12:
                    value = value[2:]
            elif field_id in ("pin_code", "annual_income"):
                value = re.sub(r"[^0-9]", "", value)
            elif field_id == "gender":
                value = self._normalize_gender(value)
            elif field_id == "dob":
                value = self._normalize_date(value)

            cleaned[field_id] = value
        return cleaned

    def _proper_case(self, text):
        skip = {"of", "the", "and", "at", "in", "on", "to"}
        return " ".join(
            w if w.lower() in skip else w.capitalize()
            for w in text.lower().split()
        )

    def _normalize_gender(self, v):
        v = v.strip().lower()
        if v in ("m", "male"): return "Male"
        if v in ("f", "female"): return "Female"
        return "Other"

    def _normalize_date(self, v):
        v = str(v).strip()
        if re.match(r"^\d{2}/\d{2}/\d{4}$", v):
            return v
        m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", v)
        if m:
            return f"{m.group(3)}/{m.group(2)}/{m.group(1)}"
        return v

    def generate_completion_report(self, form_config, final_data):
        required = [f for f in form_config.get("required_fields", []) if f.get("required", True)]
        optional = [f for f in form_config.get("required_fields", []) if not f.get("required", True)]
        filled_req = [f for f in required if final_data.get(f["id"]) and str(final_data.get(f["id"])).strip()]
        missing_req = [f for f in required if f not in filled_req]
        filled_opt = [f for f in optional if final_data.get(f["id"])]

        return {
            "total_required": len(required),
            "filled_required": len(filled_req),
            "missing_required": [f["label"] for f in missing_req],
            "total_optional": len(optional),
            "filled_optional": len(filled_opt),
            "completion_pct": round(len(filled_req) / len(required) * 100, 1) if required else 100.0,
            "is_complete": len(missing_req) == 0,
        }
