"""
Agent 6: Voice Collection Agent
Records audio, transcribes with Whisper, extracts field values using LLM.
"""

import os
import io
import json
import tempfile
from utils.llm_client import get_llm_response, extract_json_from_response


VALUE_EXTRACTION_PROMPT = """You are extracting a specific field value from a voice response.

Field: {field_id} ({field_label})
User's voice response: "{user_response}"

Extract the exact value for this field from the response.

Return ONLY valid JSON:
{{
  "extracted_value": "the extracted value",
  "confidence": 0.9,
  "normalized": "cleaned/normalized version if needed"
}}

Examples:
- Field: father_name, Response: "My father's name is Venkatesan" → extracted_value: "Venkatesan"
- Field: annual_income, Response: "One lakh fifty thousand" → extracted_value: "150000"  
- Field: occupation, Response: "I am a farmer" → extracted_value: "Farmer"
- Field: mobile_number, Response: "Nine eight seven six five four three two one zero" → extracted_value: "9876543210"
- Field: years_of_residence, Response: "I have been living here for 15 years" → extracted_value: "15"
"""

INCOME_NORMALIZATION_PROMPT = """Convert this income statement to a number in Indian Rupees:

Statement: "{income_text}"

Return ONLY the number (no commas, no currency symbol):
Examples:
- "2 lakh" → 200000
- "one lakh fifty thousand" → 150000  
- "50,000" → 50000
- "2.5 lakhs" → 250000
"""


class VoiceCollectionAgent:
    """Agent for voice-based data collection using Whisper."""
    
    def __init__(self):
        self.name = "Voice Collection Agent"
        self.sample_rate = 16000
        self.channels = 1
    
    def transcribe_audio(self, audio_data: bytes, language: str = "en") -> dict:
        """
        Transcribe audio bytes using OpenAI Whisper.
        
        Returns:
            dict with 'text', 'language', 'confidence'
        """
        print(f"[{self.name}] Transcribing audio...")
        
        try:
            import whisper
            
            # Save audio to temp file
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                tmp.write(audio_data)
                tmp_path = tmp.name
            
            # Load Whisper model
            model = whisper.load_model("base")
            
            # Transcribe
            lang_map = {"en": "english", "ta": "tamil", "hi": "hindi", "te": "telugu"}
            whisper_lang = lang_map.get(language, "english")
            
            result = model.transcribe(tmp_path, language=whisper_lang)
            
            os.unlink(tmp_path)  # Clean up temp file
            
            return {
                "text": result["text"].strip(),
                "language": result.get("language", language),
                "confidence": 0.9,
                "segments": result.get("segments", [])
            }
        except ImportError:
            return {"text": "", "language": language, "confidence": 0, "error": "whisper not installed"}
        except Exception as e:
            return {"text": "", "language": language, "confidence": 0, "error": str(e)}
    
    def extract_field_value(self, field_config: dict, user_response: str) -> dict:
        """
        Extract a specific field value from natural language voice response.
        
        Returns:
            dict with 'value', 'confidence', 'normalized'
        """
        field_id = field_config["id"]
        field_label = field_config["label"]
        
        print(f"[{self.name}] Extracting '{field_id}' from: {user_response}")
        
        # Special handling for income
        if field_id == "annual_income":
            return self._extract_income(user_response)
        
        # Use LLM for general extraction
        prompt = VALUE_EXTRACTION_PROMPT.format(
            field_id=field_id,
            field_label=field_label,
            user_response=user_response
        )
        
        response = get_llm_response(prompt)
        data = extract_json_from_response(response)
        
        if data:
            value = data.get("normalized") or data.get("extracted_value", "")
            return {
                "value": value,
                "confidence": data.get("confidence", 0.8),
                "raw_response": user_response
            }
        
        # Fallback: use the response as-is
        return {
            "value": user_response.strip(),
            "confidence": 0.5,
            "raw_response": user_response
        }
    
    def _extract_income(self, income_text: str) -> dict:
        """Special handler for income extraction."""
        prompt = INCOME_NORMALIZATION_PROMPT.format(income_text=income_text)
        response = get_llm_response(prompt).strip()
        
        # Try to get just the number
        import re
        num_match = re.search(r'\d+', response.replace(",", ""))
        if num_match:
            return {
                "value": num_match.group(0),
                "confidence": 0.85,
                "raw_response": income_text,
                "display_value": f"₹{int(num_match.group(0)):,}"
            }
        
        return {"value": income_text, "confidence": 0.4, "raw_response": income_text}
    
    def record_audio(self, duration: int = 5) -> bytes:
        """
        Record audio from microphone.
        
        Returns:
            bytes of WAV audio data
        """
        try:
            import sounddevice as sd
            import soundfile as sf
            import numpy as np
            
            print(f"[{self.name}] Recording for {duration} seconds...")
            
            recording = sd.rec(
                int(duration * self.sample_rate),
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype=np.float32
            )
            sd.wait()
            
            # Convert to WAV bytes
            buffer = io.BytesIO()
            sf.write(buffer, recording, self.sample_rate, format="WAV")
            buffer.seek(0)
            
            return buffer.read()
        except ImportError:
            return b""
        except Exception as e:
            print(f"Recording error: {e}")
            return b""
    
    def process_audio_file(self, audio_file, field_config: dict, language: str = "en") -> dict:
        """
        Full pipeline: audio file → transcription → field extraction.
        
        Returns:
            dict with 'transcript', 'value', 'confidence'
        """
        # Read audio bytes
        if hasattr(audio_file, "read"):
            audio_bytes = audio_file.read()
        else:
            audio_bytes = audio_file
        
        # Transcribe
        transcription = self.transcribe_audio(audio_bytes, language)
        transcript_text = transcription.get("text", "")
        
        if not transcript_text:
            return {
                "transcript": "",
                "value": None,
                "confidence": 0,
                "error": transcription.get("error", "Transcription failed")
            }
        
        # Extract field value
        extraction = self.extract_field_value(field_config, transcript_text)
        
        return {
            "transcript": transcript_text,
            "value": extraction.get("value"),
            "confidence": extraction.get("confidence", 0),
            "display_value": extraction.get("display_value"),
            "raw_response": transcript_text
        }
