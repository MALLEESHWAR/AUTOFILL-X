# API Setup & Troubleshooting Guide

## Current Status

✅ **Project Structure:** Ready
✅ **Environment Loading:** Configured (loads `.env` automatically)
✅ **Smart Extraction:** Enabled (regex-based fallback when API unavailable)
⚠️  **Gemini API:** Requires valid key & model access

---

## Getting a Valid Gemini API Key

### Option 1: Google AI Studio (Free, Limited)
1. Go to [ai.google.dev/aistudio](https://ai.google.dev/aistudio)
2. Click "Get API Key"
3. Create/select a Google project
4. Copy your API key
5. Set in `.env`: `GEMINI_API_KEY="your_key_here"`

### Option 2: Google Cloud Console (Requires Billing)
1. Create a project at [console.cloud.google.com](https://console.cloud.google.com)
2. Enable "Generative Language API"
3. Create an API key in Credentials
4. Set in `.env`: `GEMINI_API_KEY="your_key_here"`

---

## Setting Your API Key

### Option A: In `.env` file (Local)
Edit `.env` in your project root:
```
GEMINI_API_KEY="your_actual_key_here"
```
Then run:
```powershell
streamlit run app.py
```

### Option B: Environment Variable (Current Session)
```powershell
$env:GEMINI_API_KEY = "your_actual_key_here"
streamlit run app.py
```

### Option C: Permanent (Your User Account)
```powershell
setx GEMINI_API_KEY "your_actual_key_here"
```
Then restart PowerShell or open a new terminal window.

---

## How It Works

```
Step 1: App starts
   ↓
Step 2: Loads .env (looks for GEMINI_API_KEY)
   ↓
Step 3: User uploads document
   ↓
Step 4: OCR extracts text
   ↓
Step 5: Try Gemini API
   ├─ SUCCESS → Returns real AI extraction
   └─ FAIL → Falls back to smart regex extraction
   ↓
Step 6: Display results (real or regex-based)
```

---

## Troubleshooting

### "No API key configured"
- **Cause:** `GEMINI_API_KEY` env var not found
- **Fix:** 
  1. Add to `.env`: `GEMINI_API_KEY="your_key"`
  2. Or run: `$env:GEMINI_API_KEY = "your_key"` in PowerShell
  3. Restart Streamlit

### "404 models not found"
- **Cause:** API key valid but no model access
- **Fix:**
  1. Check your key at [ai.google.dev/aistudio](https://ai.google.dev/aistudio)
  2. Try creating a new key if the old one is restricted
  3. Ensure you're using a free-tier key from AI Studio

### Extraction still returns generic demo data
- **Cause:** API unavailable but regex fallback can't parse your OCR text
- **Fix:** 
  1. Check OCR output contains clear patterns (Aadhaar number, name, DOB)
  2. Regex looks for: "Name:", "DOB:", "Aadhaar Number:", "Gender:", etc.
  3. Improve OCR by uploading clearer document images

---

## What Works Without API

- ✅ OCR (document image reading)
- ✅ Rule-based entity extraction (regex patterns)
- ✅ Form field mapping
- ✅ Manual input for missing fields
- ✅ Validation checks
- ✅ PDF generation

## What Needs API

- ⚠️ Vision-based document reading (image understanding)
- ⚠️ LLM-powered entity extraction (AI entity finding)
- ⚠️ Voice question answering (LLM translations)

---

## Testing Your Setup

Run this in PowerShell:
```powershell
python -c "import os; from dotenv import load_dotenv; load_dotenv(); print('API Key Present:', bool(os.getenv('GEMINI_API_KEY')))"
```

Or test full extraction:
```powershell
python -c "from utils.llm_client import get_llm_response; print(get_llm_response('Extract JSON from: Name: Test DOB: 01/01/2000'))"
```

---

## Support

- Check `.env` is in project root and not in `.gitignore` (local only)
- Never commit `.env` with real API keys
- Use `GEMINI_API_KEY=""` as placeholder for team sharing

