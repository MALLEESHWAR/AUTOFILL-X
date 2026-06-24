<<<<<<< HEAD
# 🏛️ CitizenAI
### Agentic AI System for Intelligent Government Form Completion

---

## 🚀 Quick Start

```bash
# 1. Clone / unzip the project
cd citizenai

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set your API key
cp .env.example .env
# Edit .env and add:  GEMINI_API_KEY=your_key_here

# 5. Run
streamlit run app.py
```

---

## 🤖 Multi-Agent Architecture

| # | Agent | Responsibility |
|---|-------|----------------|
| 1 | **Document Understanding Agent** | OCR (EasyOCR/PaddleOCR), document classification |
| 2 | **Entity Extraction Agent** | LLM-powered JSON extraction from OCR text |
| 3 | **Form Understanding Agent** | Loads & parses JSON form schemas |
| 4 | **Form Mapping Agent** | Matches extracted entities to form fields |
| 5 | **Missing Field Detection Agent** | Identifies unfilled required fields |
| 6 | **Voice Collection Agent** | Whisper STT + LLM value extraction |
| 7 | **Validation Agent** | Field-level rules + Aadhaar Verhoeff check |
| 8 | **Form Completion Agent** | Merges all sources, normalises values |
| 9 | **PDF Generation Agent** | Produces professional A4 certificate PDF |

---

## 📋 Supported Forms

| Form | File | Description |
|------|------|-------------|
| Income Certificate | `income_certificate.json` | Annual income certification |
| Community Certificate | `community_certificate.json` | Caste / community for reservations |
| Nativity Certificate | `nativity_certificate.json` | Domicile / residence proof |
| Old Age Pension | `pension_application.json` | NSAP pension application |

### ➕ Adding a New Form
Create `forms/my_new_form.json` — the system auto-discovers it:
```json
{
  "form_id": "my_new_form",
  "form_name": "My New Certificate",
  "issuing_authority": "District Collector",
  "required_fields": [
    {"id": "name", "label": "Full Name", "type": "text", "required": true, "source": "document"},
    {"id": "custom_field", "label": "Custom Field", "type": "text", "required": true, "source": "voice"}
  ],
  "voice_questions": {
    "custom_field": "Please say your custom field value."
  },
  "validation_rules": {}
}
```

---

## 🔄 AI Workflow

```
User selects form
       ↓
User uploads Aadhaar / PAN / Voter ID / Driving License / Passport
       ↓
Document Understanding Agent  →  OCR text extraction
       ↓
Entity Extraction Agent        →  Structured JSON entities
       ↓
Form Mapping Agent             →  Auto-fill matching fields
       ↓
Missing Field Detection Agent  →  Identify gaps
       ↓
Voice Collection Agent         →  Ask ONLY missing questions one-by-one
       ↓
Validation Agent               →  Verify all values
       ↓
Form Completion Agent          →  Merge + normalise
       ↓
PDF Generation Agent           →  Professional A4 certificate
       ↓
Download ✅
```

---

## 📁 Project Structure

```
citizenai/
├── app.py                          # Streamlit UI (8 pages)
├── requirements.txt
├── .env.example                    # API key template
├── .streamlit/
│   └── config.toml                 # Theme (navy + gold)
│
├── agents/
│   ├── document_agent.py           # Agent 1: OCR + classification
│   ├── entity_agent.py             # Agent 2: Entity extraction
│   ├── form_agents.py              # Agents 3,4,5: Form understanding, mapping, missing
│   ├── voice_agent.py              # Agent 6: Whisper + LLM extraction
│   ├── validation_agent.py         # Agent 7: Validation + Verhoeff
│   ├── completion_agent.py         # Agent 8: Merge + normalise
│   └── pdf_agent.py                # Agent 9: ReportLab PDF
│
├── forms/
│   ├── income_certificate.json
│   ├── community_certificate.json
│   ├── nativity_certificate.json
│   └── pension_application.json
│
├── knowledge_base/
│   └── rag_engine.py               # ChromaDB RAG + keyword fallback
│
├── ocr/
│   └── ocr_engine.py               # EasyOCR / PaddleOCR wrapper
│
├── database/
│   └── db_manager.py               # SQLite session storage
│
├── utils/
│   ├── config.py                   # Centralised config
│   └── llm_client.py               # Gemini / OpenAI unified client
│
└── voice/                          # Audio utilities (future expansion)
```

---

## 🌐 Multilingual Support

| Language | Code | Voice | UI |
|----------|------|-------|----|
| English | `en` | ✅ | ✅ |
| Tamil | `ta` | ✅ | ✅ (via LLM translation) |
| Hindi | `hi` | ✅ | ✅ |
| Telugu | `te` | ✅ | ✅ |

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| UI | Streamlit |
| LLM | Groq / Gemini 2.0 Flash / GPT-4o |
| OCR | EasyOCR / PaddleOCR |
| Speech-to-Text | OpenAI Whisper |
| Vector Store | ChromaDB |
| PDF | ReportLab + fpdf2 |
| Database | SQLite |
| Image | Pillow |

---

## ⚙️ Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GROQ_API_KEY` | Groq API key (preferred text LLM) | — |
| `GROQ_MODEL` | Groq chat model | `llama-3.1-8b-instant` |
| `GEMINI_API_KEY` | Google Gemini API key | — |
| `OPENAI_API_KEY` | OpenAI API key (fallback) | — |
| `OCR_ENGINE` | `easyocr` or `paddle` | `easyocr` |
| `WHISPER_MODEL` | `tiny` / `base` / `small` | `base` |
| `VOICE_RECORD_SECONDS` | Mic recording duration | `6` |

---

## 🗄️ Database Schema (SQLite)

```sql
sessions              -- session_id, form_type, status, timestamps
extracted_entities    -- raw OCR text, extracted JSON per session
form_data             -- individual field values + source (document/voice/manual)
voice_interactions    -- questions asked, responses, extracted values
completed_forms       -- final merged JSON + PDF path
```

---

## 💡 Features Without API Key

CitizenAI works partially without an API key:
- ✅ Form selection and field display
- ✅ File upload and document preview
- ✅ Rule-based OCR keyword entity extraction (Aadhaar number, PIN, mobile, DOB, gender)
- ✅ Form mapping and missing field detection
- ✅ Manual text input for all fields
- ✅ Validation (Aadhaar checksum, PAN format, mobile, PIN)
- ✅ PDF generation
- ⚠️ LLM-powered entity extraction (requires key)
- ⚠️ Vision-based document reading (requires key)
- ⚠️ Voice question translation (requires key)
- ⚠️ RAG answers (requires key)

---

## 📄 License

MIT License — CitizenAI is open source.
=======
# AUTOFILL-X
AI POWERED FORM FILLING ASSISTANT
>>>>>>> 908ecfa225aacd1c06de9f438470685ac0c06b4c
