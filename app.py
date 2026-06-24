"""
CitizenAI — Agentic AI System for Intelligent Government Form Completion
Main Streamlit Application
"""

import os
import sys
import json
import uuid
import time
import io
import base64
from pathlib import Path

# ── ensure project root is on the path ──────────────────────────────────────
ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
from dotenv import load_dotenv

# Load environment variables from .env in project root (if present)
load_dotenv(dotenv_path=ROOT / ".env")

import streamlit as st
from streamlit_option_menu import option_menu   # pip install streamlit-option-menu

# ── page config MUST be first Streamlit call ────────────────────────────────
st.set_page_config(
    page_title="CitizenAI",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── lazy imports (allow app to load without heavy ML libs installed) ─────────
def _import_agents():
    from agents.document_agent   import DocumentUnderstandingAgent
    from agents.entity_agent     import EntityExtractionAgent
    from agents.form_agents      import FormUnderstandingAgent, FormMappingAgent, MissingFieldDetectionAgent
    from agents.voice_agent      import VoiceCollectionAgent
    from agents.validation_agent import ValidationAgent
    from agents.completion_agent import FormCompletionAgent
    from agents.pdf_agent        import PDFGenerationAgent
    from knowledge_base.rag_engine import RAGEngine
    from database.db_manager     import save_session, save_extracted_entities, save_form_field, save_voice_interaction, save_completed_form
    return (DocumentUnderstandingAgent, EntityExtractionAgent,
            FormUnderstandingAgent, FormMappingAgent, MissingFieldDetectionAgent,
            VoiceCollectionAgent, ValidationAgent, FormCompletionAgent,
            PDFGenerationAgent, RAGEngine,
            save_session, save_extracted_entities, save_form_field,
            save_voice_interaction, save_completed_form)

# ── global CSS ───────────────────────────────────────────────────────────────
NAVY   = "#1a2744"
GOLD   = "#c8a84b"
WHITE  = "#ffffff"
LIGHT  = "#f0f4fb"
GREEN  = "#16a34a"
AMBER  = "#d97706"
RED    = "#dc2626"

st.markdown(f"""
<style>
/* ── global resets ── */
html, body, [data-testid="stAppViewContainer"] {{
    background: {LIGHT};
    font-family: 'Segoe UI', system-ui, sans-serif;
}}
[data-testid="stSidebar"] {{
    background: {NAVY} !important;
}}
[data-testid="stSidebar"] * {{ color: {WHITE} !important; }}

/* ── header banner ── */
.ai-header {{
    background: linear-gradient(135deg, {NAVY} 0%, #2d3d6e 60%, #1a2744 100%);
    border-radius: 16px;
    padding: 28px 36px;
    margin-bottom: 24px;
    color: white;
    display: flex;
    align-items: center;
    gap: 20px;
    box-shadow: 0 8px 32px rgba(26,39,68,.18);
}}
.ai-header h1 {{ margin: 0; font-size: 2.1rem; font-weight: 800; letter-spacing: -1px; }}
.ai-header p  {{ margin: 4px 0 0; opacity: .82; font-size: .97rem; }}

/* ── cards ── */
.card {{
    background: {WHITE};
    border-radius: 14px;
    padding: 22px 26px;
    margin-bottom: 18px;
    box-shadow: 0 2px 12px rgba(0,0,0,.07);
    border: 1px solid #e2e8f0;
}}
.card-title {{
    font-size: 1.05rem;
    font-weight: 700;
    color: {NAVY};
    margin-bottom: 12px;
    border-bottom: 2px solid {GOLD};
    padding-bottom: 6px;
    display: inline-block;
}}

/* ── agent status pills ── */
.agent-pill {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: #e8edf8;
    border: 1px solid #c5d0ea;
    border-radius: 20px;
    padding: 4px 14px;
    font-size: .82rem;
    font-weight: 600;
    color: {NAVY};
    margin: 3px;
}}
.agent-pill.active {{
    background: {NAVY};
    color: {WHITE};
    border-color: {NAVY};
    animation: pulse 1.4s infinite;
}}
.agent-pill.done  {{ background: #dcfce7; color: {GREEN}; border-color: #86efac; }}
@keyframes pulse {{
    0%,100% {{ opacity:1; }} 50% {{ opacity:.65; }}
}}

/* ── field rows in extraction view ── */
.field-row {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 9px 14px;
    border-radius: 8px;
    margin-bottom: 5px;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
}}
.field-label {{ font-size: .82rem; color: #64748b; font-weight: 600; text-transform: uppercase; letter-spacing: .05em; }}
.field-value {{ font-size: .95rem; color: {NAVY}; font-weight: 700; }}
.field-source-doc  {{ font-size: .72rem; background: #dbeafe; color: #1d4ed8; padding: 2px 8px; border-radius: 10px; }}
.field-source-voice{{ font-size: .72rem; background: #fef3c7; color: #92400e; padding: 2px 8px; border-radius: 10px; }}
.field-missing {{ background: #fff7ed; border-color: #fed7aa; }}

/* ── progress bar override ── */
.stProgress > div > div > div {{ background: {GOLD}; }}

/* ── primary button ── */
.stButton > button {{
    background: {NAVY} !important;
    color: {WHITE} !important;
    border-radius: 10px !important;
    font-weight: 700 !important;
    border: none !important;
    transition: .2s;
}}
.stButton > button:hover {{ background: #2d3d6e !important; transform: translateY(-1px); }}

/* ── form selection cards ── */
.form-option {{
    background: white;
    border: 2px solid #e2e8f0;
    border-radius: 14px;
    padding: 20px;
    text-align: center;
    cursor: pointer;
    transition: .2s;
}}
.form-option:hover, .form-option.selected {{
    border-color: {NAVY};
    box-shadow: 0 4px 20px rgba(26,39,68,.15);
    transform: translateY(-2px);
}}
.voice-box {{
    background: linear-gradient(135deg,#fff8e7,#fef3c7);
    border: 2px solid {GOLD};
    border-radius: 14px;
    padding: 24px;
    text-align: center;
    margin: 18px 0;
}}
.mic-icon {{ font-size: 3rem; margin-bottom: 8px; }}

/* ── chat bubbles ── */
.chat-user {{ background:#dbeafe; border-radius:14px 14px 4px 14px; padding:10px 15px; margin:6px 0; max-width:78%; margin-left:auto; color:{NAVY}; }}
.chat-ai   {{ background:white; border:1px solid #e2e8f0; border-radius:14px 14px 14px 4px; padding:10px 15px; margin:6px 0; max-width:80%; color:{NAVY}; }}

/* ── step indicator ── */
.step-bar {{ display:flex; gap:0; margin-bottom:24px; }}
.step {{ flex:1; text-align:center; padding:8px 4px; font-size:.78rem; font-weight:600; color:#94a3b8; border-bottom:3px solid #e2e8f0; }}
.step.active {{ color:{NAVY}; border-bottom-color:{GOLD}; }}
.step.done   {{ color:{GREEN}; border-bottom-color:{GREEN}; }}

/* ── sidebar logo ── */
.sidebar-logo {{ text-align:center; padding: 20px 10px 10px; }}
.sidebar-logo h2 {{ color:white; font-size:1.4rem; margin:8px 0 2px; font-weight:800; }}
.sidebar-logo p  {{ color:#94a3b8; font-size:.78rem; margin:0; }}
</style>
""", unsafe_allow_html=True)

# ── session-state initialisation ─────────────────────────────────────────────
DEFAULTS = dict(
    session_id=str(uuid.uuid4()),
    page="home",
    selected_form=None,
    form_config=None,
    ocr_result=None,
    document_type=None,
    extracted_entities={},
    mapped_fields={},
    voice_data={},
    manual_data={},
    final_data={},
    missing_fields=[],
    voice_queue=[],
    voice_index=0,
    validation_result=None,
    pdf_bytes=None,
    language="en",
    chat_history=[],
    agent_log=[],
)
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── helpers ──────────────────────────────────────────────────────────────────
def log_agent(name: str, message: str, status: str = "done"):
    st.session_state.agent_log.append({"agent": name, "msg": message, "status": status})

def go(page: str):
    st.session_state.page = page
    st.rerun()

def get_form_emoji(form_id: str) -> str:
    return {"income_certificate": "💰", "community_certificate": "👥", "nativity_certificate": "🏡", "pension_application": "🏦"}.get(form_id, "📄")

def render_step_bar(current: str):
    steps = [
        ("select",   "1 · Select Form"),
        ("upload",   "2 · Upload Doc"),
        ("extract",  "3 · AI Extraction"),
        ("voice",    "4 · Voice Fill"),
        ("validate", "5 · Validate"),
        ("preview",  "6 · Preview"),
        ("download", "7 · Download"),
    ]
    order = [s[0] for s in steps]
    cur_idx = order.index(current) if current in order else 0
    html = '<div class="step-bar">'
    for i, (key, label) in enumerate(steps):
        cls = "done" if i < cur_idx else ("active" if i == cur_idx else "")
        html += f'<div class="step {cls}">{label}</div>'
    html += "</div>"
    st.markdown(html, unsafe_allow_html=True)

def render_agent_pills():
    agents = [
        ("📄 Document Agent",     "doc"),
        ("🔍 Entity Agent",       "entity"),
        ("📋 Form Agent",         "form"),
        ("🔗 Mapping Agent",      "map"),
        ("❓ Missing Field Agent","missing"),
        ("🎤 Voice Agent",        "voice"),
        ("✅ Validation Agent",   "validate"),
        ("📝 Completion Agent",   "complete"),
        ("📄 PDF Agent",          "pdf"),
    ]
    active_map = {
        "upload":   ["doc"],
        "extract":  ["doc","entity","form","map","missing"],
        "voice":    ["voice"],
        "validate": ["validate","complete"],
        "download": ["pdf"],
    }
    active_now = active_map.get(st.session_state.page, [])
    done_pages = ["extract","voice","validate","preview","download"]
    done_agents = set()
    if st.session_state.page in done_pages[1:]:
        done_agents.update(["doc","entity","form","map","missing"])
    if st.session_state.page in ["validate","preview","download"]:
        done_agents.add("voice")
    if st.session_state.page in ["preview","download"]:
        done_agents.update(["validate","complete"])
    if st.session_state.page == "download":
        done_agents.add("pdf")

    html = ""
    for label, key in agents:
        if key in active_now:
            html += f'<span class="agent-pill active">⚡ {label}</span>'
        elif key in done_agents:
            html += f'<span class="agent-pill done">✔ {label}</span>'
        else:
            html += f'<span class="agent-pill">{label}</span>'
    st.markdown(html, unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div class="sidebar-logo">
        <div style="font-size:2.5rem">🏛️</div>
        <h2>CitizenAI</h2>
        <p>Agentic Form Assistant</p>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("---")

    pages = {
        "🏠 Home":            "home",
        "📋 Select Form":     "select",
        "📤 Upload Document": "upload",
        "🔍 AI Extraction":   "extract",
        "🎤 Voice Collection":"voice",
        "💬 AI Chat":         "chat",
        "👁️ Preview":         "preview",
        "📥 Download PDF":    "download",
    }
    for label, key in pages.items():
        btn_style = "background:#c8a84b;color:#1a2744;font-weight:800;" if st.session_state.page == key else ""
        if st.sidebar.button(label, key=f"nav_{key}", use_container_width=True):
            st.session_state.page = key
            st.rerun()

    st.markdown("---")
    st.markdown("**🌐 Language**")
    lang = st.selectbox("", ["English","Tamil","Hindi","Telugu"], label_visibility="collapsed")
    st.session_state.language = {"English":"en","Tamil":"ta","Hindi":"hi","Telugu":"te"}[lang]

    if st.session_state.selected_form:
        st.markdown("---")
        st.markdown(f"**📋 Form:** {st.session_state.form_config.get('form_name','') if st.session_state.form_config else ''}")
        if st.session_state.final_data or st.session_state.mapped_fields:
            data = st.session_state.final_data or st.session_state.mapped_fields
            total = len(st.session_state.form_config.get("required_fields",[])) if st.session_state.form_config else 1
            pct = min(100, int(len(data) / max(total,1) * 100))
            st.progress(pct / 100)
            st.markdown(f"<small>{pct}% complete</small>", unsafe_allow_html=True)

    st.markdown("---")
    if st.button("🔄 New Session", use_container_width=True):
        for k, v in DEFAULTS.items():
            st.session_state[k] = v
        st.session_state.session_id = str(uuid.uuid4())
        st.rerun()

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: HOME
# ─────────────────────────────────────────────────────────────────────────────
def page_home():
    st.markdown("""
    <div class="ai-header">
        <div style="font-size:3rem">🏛️</div>
        <div>
            <h1>CitizenAI</h1>
            <p>Agentic AI System for Intelligent Government Form Completion · Powered by Multi-Agent AI</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    for col, icon, title, desc in [
        (c1, "📄", "Upload Any Document", "Aadhaar · PAN · Voter ID · Driving License · Passport"),
        (c2, "🤖", "AI Does the Work",    "OCR → Entity Extraction → Form Mapping — automatically"),
        (c3, "🎤", "Voice for the Rest",  "AI asks only the missing questions, one at a time"),
    ]:
        col.markdown(f"""
        <div class="card" style="text-align:center">
            <div style="font-size:2.4rem">{icon}</div>
            <div class="card-title">{title}</div>
            <p style="color:#64748b;font-size:.88rem">{desc}</p>
        </div>""", unsafe_allow_html=True)

    st.markdown("### 🤖 AI Agent Pipeline")
    render_agent_pills()

    st.markdown("### 📋 Supported Forms")
    form_info = [
        ("income_certificate",    "💰", "Income Certificate",        "Certifies annual family income for scholarships & welfare"),
        ("community_certificate", "👥", "Community Certificate",     "Certifies caste/community for reservations & benefits"),
        ("nativity_certificate",  "🏡", "Nativity Certificate",      "Proves domicile/residence for state-quota admissions"),
        ("pension_application",   "🏦", "Old Age Pension",           "NSAP pension application for senior citizens"),
    ]
    row1 = st.columns(2)
    row2 = st.columns(2)
    cols = [row1[0], row1[1], row2[0], row2[1]]
    for col, (fid, icon, name, desc) in zip(cols, form_info):
        with col:
            st.markdown(f"""
            <div class="card" style="text-align:center">
                <div style="font-size:2rem">{icon}</div>
                <div class="card-title">{name}</div>
                <p style="color:#64748b;font-size:.84rem">{desc}</p>
            </div>""", unsafe_allow_html=True)
            if st.button(f"Apply →", key=f"home_{fid}", use_container_width=True):
                st.session_state.selected_form = fid
                go("select")

    st.markdown("---")
    st.info("💡 **Tip:** Upload your Aadhaar card and let CitizenAI fill most of the form automatically!")

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: SELECT FORM
# ─────────────────────────────────────────────────────────────────────────────
def page_select():
    st.markdown('<div class="card-title" style="font-size:1.4rem">📋 Select Government Form</div>', unsafe_allow_html=True)
    render_step_bar("select")

    try:
        (DocumentUnderstandingAgent, EntityExtractionAgent,
         FormUnderstandingAgent, FormMappingAgent, MissingFieldDetectionAgent,
         VoiceCollectionAgent, ValidationAgent, FormCompletionAgent,
         PDFGenerationAgent, RAGEngine,
         save_session, save_extracted_entities, save_form_field,
         save_voice_interaction, save_completed_form) = _import_agents()
        form_agent = FormUnderstandingAgent()
        forms = form_agent.list_available_forms()
    except Exception as e:
        st.error(f"Could not load forms: {e}")
        return

    cols = st.columns(len(forms))
    for col, form in zip(cols, forms):
        with col:
            icon = get_form_emoji(form["id"])
            selected = st.session_state.selected_form == form["id"]
            border = f"border:2px solid {NAVY}" if selected else "border:2px solid #e2e8f0"
            st.markdown(f"""
            <div class="card" style="text-align:center;{border};cursor:pointer">
                <div style="font-size:2.4rem">{icon}</div>
                <div style="font-weight:700;color:{NAVY};margin:8px 0 4px">{form['name']}</div>
                <div style="font-size:.8rem;color:#64748b">{form['description'][:70]}…</div>
                <div style="margin-top:10px;font-size:.78rem;color:{GOLD};font-weight:600">{form['field_count']} fields</div>
            </div>""", unsafe_allow_html=True)
            btn_label = "✔ Selected" if selected else "Select"
            if st.button(btn_label, key=f"sel_{form['id']}", use_container_width=True):
                st.session_state.selected_form = form["id"]
                try:
                    st.session_state.form_config = form_agent.load_form(form["id"])
                except Exception as ex:
                    st.error(str(ex))
                st.rerun()

    if st.session_state.selected_form and st.session_state.form_config:
        fc = st.session_state.form_config
        st.markdown(f"### {get_form_emoji(st.session_state.selected_form)} {fc['form_name']} — Required Fields")
        req_fields = fc.get("required_fields", [])
        col_a, col_b = st.columns(2)
        for i, field in enumerate(req_fields):
            col = col_a if i % 2 == 0 else col_b
            src_badge = (
                '<span class="field-source-doc">📄 From Document</span>' if field.get("source") == "document"
                else '<span class="field-source-voice">🎤 Via Voice</span>'
            )
            req_badge = "🔴 Required" if field.get("required", True) else "🟡 Optional"
            col.markdown(f"""
            <div class="field-row">
                <div>
                    <div class="field-label">{field['label']}</div>
                    <div style="font-size:.75rem;color:#94a3b8">{req_badge}</div>
                </div>
                {src_badge}
            </div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("▶ Continue to Upload Document →", use_container_width=True):
            go("upload")

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: UPLOAD DOCUMENT
# ─────────────────────────────────────────────────────────────────────────────
def page_upload():
    if not st.session_state.selected_form:
        st.warning("Please select a form first.")
        if st.button("← Go to Select Form"): go("select")
        return

    st.markdown('<div class="card-title" style="font-size:1.4rem">📤 Upload Identity Document</div>', unsafe_allow_html=True)
    render_step_bar("upload")
    render_agent_pills()

    fc = st.session_state.form_config or {}
    st.info(f"🏛️ **{fc.get('form_name','')}** — Upload your Aadhaar, PAN, Voter ID, Driving License, or Passport")

    uploaded = st.file_uploader(
        "Drag & drop or browse your document",
        type=["pdf","png","jpg","jpeg","webp"],
        help="Supported: PDF, PNG, JPG, JPEG, WEBP"
    )

    doc_types = {
        "aadhaar":         ("Aadhaar Card",     "🪪"),
        "pan":             ("PAN Card",          "💳"),
        "voter_id":        ("Voter ID",          "🗳️"),
        "driving_license": ("Driving License",   "🚗"),
        "passport":        ("Passport",          "📘"),
    }
    st.markdown("#### Or select document type manually:")
    dcols = st.columns(len(doc_types))
    for col, (key, (name, icon)) in zip(dcols, doc_types.items()):
        with col:
            st.markdown(f"""
            <div class="card" style="text-align:center;padding:12px">
                <div style="font-size:1.8rem">{icon}</div>
                <div style="font-size:.8rem;font-weight:600;color:{NAVY}">{name}</div>
            </div>""", unsafe_allow_html=True)

    if uploaded:
        preview_col, info_col = st.columns([1, 1])
        with preview_col:
            if uploaded.type.startswith("image"):
                st.image(uploaded, caption="Uploaded Document", use_container_width=True)
            else:
                st.markdown(f"""
                <div class="card" style="text-align:center;padding:30px">
                    <div style="font-size:3rem">📄</div>
                    <div style="font-weight:700;color:{NAVY}">{uploaded.name}</div>
                    <div style="color:#64748b">{uploaded.size//1024} KB · PDF</div>
                </div>""", unsafe_allow_html=True)

        with info_col:
            st.markdown(f"""
            <div class="card">
                <div class="card-title">Document Details</div>
                <div class="field-row"><span class="field-label">File Name</span><span class="field-value">{uploaded.name}</span></div>
                <div class="field-row"><span class="field-label">File Type</span><span class="field-value">{uploaded.type}</span></div>
                <div class="field-row"><span class="field-label">File Size</span><span class="field-value">{uploaded.size//1024} KB</span></div>
            </div>""", unsafe_allow_html=True)

            if st.button("🤖 Analyse with AI Agents →", use_container_width=True):
                with st.spinner("🔍 AI agents are reading your document…"):
                    try:
                        (DocumentUnderstandingAgent, EntityExtractionAgent,
                         FormUnderstandingAgent, FormMappingAgent, MissingFieldDetectionAgent,
                         VoiceCollectionAgent, ValidationAgent, FormCompletionAgent,
                         PDFGenerationAgent, RAGEngine,
                         save_session, save_extracted_entities, save_form_field,
                         save_voice_interaction, save_completed_form) = _import_agents()

                        # Step 1: OCR
                        doc_agent   = DocumentUnderstandingAgent()
                        file_bytes  = uploaded.read()
                        doc_result  = doc_agent.process_document(io.BytesIO(file_bytes), uploaded.name)

                        # Step 2: Entity Extraction
                        ent_agent = EntityExtractionAgent()
                        entities  = ent_agent.extract(
                            doc_result.get("raw_text",""),
                            doc_result.get("document_type","other"),
                            doc_result.get("image_base64")
                        )

                        # Step 3: Form Mapping
                        map_agent  = FormMappingAgent()
                        fc_config  = st.session_state.form_config
                        mapped     = map_agent.map_entities_to_form(entities, fc_config)

                        # Step 4: Find missing fields
                        miss_agent   = MissingFieldDetectionAgent()
                        missing      = miss_agent.find_missing_fields(fc_config, mapped)
                        voice_fields = miss_agent.get_voice_collectible_fields(missing, fc_config)

                        # Persist to DB
                        save_session(st.session_state.session_id, st.session_state.selected_form)
                        save_extracted_entities(
                            st.session_state.session_id,
                            doc_result.get("document_type"),
                            doc_result.get("raw_text",""),
                            entities
                        )
                        for fid, val in mapped.items():
                            save_form_field(st.session_state.session_id, fid, val, "document")

                        # Save to session
                        st.session_state.ocr_result         = doc_result
                        st.session_state.document_type      = doc_result.get("document_type")
                        st.session_state.extracted_entities = entities
                        st.session_state.mapped_fields      = mapped
                        st.session_state.missing_fields     = missing
                        st.session_state.voice_queue        = voice_fields
                        st.session_state.voice_index        = 0

                        log_agent("Document Agent",   f"Detected: {doc_result.get('document_type','unknown')}")
                        log_agent("Entity Agent",     f"Extracted {len(entities)} entities")
                        log_agent("Mapping Agent",    f"Mapped {len(mapped)} fields")
                        log_agent("Missing Agent",    f"{len(missing)} fields still needed")

                        go("extract")
                    except Exception as e:
                        st.error(f"AI processing error: {e}")
                        import traceback; traceback.print_exc()

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: AI EXTRACTION RESULTS
# ─────────────────────────────────────────────────────────────────────────────
def page_extract():
    if not st.session_state.mapped_fields and not st.session_state.extracted_entities:
        st.warning("No extraction results yet. Please upload a document first.")
        if st.button("← Upload Document"): go("upload")
        return

    st.markdown('<div class="card-title" style="font-size:1.4rem">🔍 AI Extraction Results</div>', unsafe_allow_html=True)
    render_step_bar("extract")
    render_agent_pills()

    fc  = st.session_state.form_config or {}
    doc_type = st.session_state.document_type or "unknown"
    mapped   = st.session_state.mapped_fields or {}
    missing  = st.session_state.missing_fields or []

    # Summary banner
    total    = len(fc.get("required_fields", []))
    found    = len(mapped)
    miss_cnt = len(missing)
    pct      = int(found / max(total, 1) * 100)

    st.markdown(f"""
    <div class="ai-header" style="padding:18px 26px">
        <div style="font-size:2rem">📊</div>
        <div style="flex:1">
            <b>Extraction Summary — {doc_type.replace('_',' ').title()}</b><br>
            <small>✅ {found} fields auto-filled &nbsp;|&nbsp; ❓ {miss_cnt} fields need voice input &nbsp;|&nbsp; {pct}% complete</small>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.progress(pct / 100)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f'<div class="card-title">✅ Auto-Filled from {doc_type.replace("_"," ").title()}</div>', unsafe_allow_html=True)
        if mapped:
            for field in fc.get("required_fields", []):
                fid = field["id"]
                val = mapped.get(fid)
                if val:
                    display_val = val
                    if fid == "aadhaar_number" and len(str(val)) == 12:
                        display_val = f"{val[:4]} {val[4:8]} {val[8:]}"
                    st.markdown(f"""
                    <div class="field-row">
                        <div>
                            <div class="field-label">{field['label']}</div>
                            <div class="field-value">{display_val}</div>
                        </div>
                        <span class="field-source-doc">📄 Document</span>
                    </div>""", unsafe_allow_html=True)
        else:
            st.info("No fields could be auto-filled. Please check your document quality.")

    with col2:
        st.markdown('<div class="card-title">❓ Missing — Will Collect via Voice</div>', unsafe_allow_html=True)
        if missing:
            for field in missing:
                st.markdown(f"""
                <div class="field-row field-missing">
                    <div>
                        <div class="field-label">{field['label']}</div>
                        <div style="font-size:.78rem;color:#d97706">Not found in document</div>
                    </div>
                    <span class="field-source-voice">🎤 Voice</span>
                </div>""", unsafe_allow_html=True)
        else:
            st.success("🎉 All required fields were found in the document!")

    # Raw OCR text expander
    with st.expander("🔎 View Raw OCR Text"):
        raw = (st.session_state.ocr_result or {}).get("raw_text","")
        st.text_area("OCR Output", raw or "(empty)", height=150, disabled=True)

    st.markdown("---")
    if missing:
        st.info(f"🎤 **Voice Collection Agent** will ask you {len(missing)} question(s) to complete the form.")
        if st.button("▶ Continue to Voice Collection →", use_container_width=True):
            go("voice")
    else:
        st.success("✅ All fields complete! Proceeding to validation.")
        if st.button("▶ Continue to Validation →", use_container_width=True):
            # Merge and move on
            st.session_state.final_data = {**st.session_state.mapped_fields, **st.session_state.voice_data}
            go("validate")

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: VOICE COLLECTION AGENT
# ─────────────────────────────────────────────────────────────────────────────
def page_voice():
    if not st.session_state.form_config:
        st.warning("Please select a form and upload a document first.")
        if st.button("← Go to Home"): go("home")
        return

    st.markdown('<div class="card-title" style="font-size:1.4rem">🎤 Voice Collection Agent</div>', unsafe_allow_html=True)
    render_step_bar("voice")
    render_agent_pills()

    queue = st.session_state.voice_queue
    idx   = st.session_state.voice_index

    # All collected
    if idx >= len(queue):
        st.success("🎉 All missing fields have been collected!")

        st.markdown("### 📋 Voice-Collected Data")
        for fid, val in st.session_state.voice_data.items():
            label = next(
                (f["label"] for f in st.session_state.form_config.get("required_fields",[]) if f["id"] == fid),
                fid.replace("_"," ").title()
            )
            st.markdown(f"""
            <div class="field-row">
                <div><div class="field-label">{label}</div><div class="field-value">{val}</div></div>
                <span class="field-source-voice">🎤 Voice</span>
            </div>""", unsafe_allow_html=True)

        if st.button("▶ Continue to Validation →", use_container_width=True):
            merged = {**st.session_state.mapped_fields, **st.session_state.voice_data, **st.session_state.manual_data}
            st.session_state.final_data = merged
            go("validate")
        return

    current_field = queue[idx]
    fid    = current_field["id"]
    label  = current_field["label"]
    total  = len(queue)
    pct    = idx / max(total, 1)

    st.progress(pct)
    st.markdown(f"**Question {idx+1} of {total}**")

    # AI voice question
    try:
        (_, _, FormUnderstandingAgent, *_,
         save_session, save_extracted_entities, save_form_field,
         save_voice_interaction, save_completed_form) = _import_agents()
        form_und = FormUnderstandingAgent()
        question = form_und.get_voice_question(
            st.session_state.form_config, fid, st.session_state.language
        )
    except Exception:
        question = f"Please provide your {label}."

    st.markdown(f"""
    <div class="voice-box">
        <div class="mic-icon">🎤</div>
        <div style="font-size:1.25rem;font-weight:700;color:{NAVY};margin-bottom:6px">{question}</div>
        <div style="color:#92400e;font-size:.85rem">Field: <b>{label}</b></div>
    </div>""", unsafe_allow_html=True)

    # Previously filled fields summary
    if st.session_state.mapped_fields:
        with st.expander("📄 Already filled from document"):
            for k, v in st.session_state.mapped_fields.items():
                lbl = next((f["label"] for f in st.session_state.form_config.get("required_fields",[]) if f["id"] == k), k)
                st.markdown(f"**{lbl}:** {v}")

    tab_audio, tab_type = st.tabs(["🎤 Record Voice", "⌨️ Type Answer"])

    with tab_audio:
        st.markdown("#### Upload an audio file (.wav / .mp3 / .m4a)")
        audio_file = st.file_uploader(
            "Upload audio response", type=["wav","mp3","m4a","ogg"],
            key=f"audio_{idx}", label_visibility="collapsed"
        )
        if audio_file:
            st.audio(audio_file)
            if st.button("🤖 Transcribe & Extract", key=f"trans_{idx}", use_container_width=True):
                with st.spinner("🎤 AI is listening…"):
                    try:
                        (_, _, _, _, _, VoiceCollectionAgent, _, _, _, _,
                         save_session, save_extracted_entities, save_form_field,
                         save_voice_interaction, save_completed_form) = _import_agents()
                        v_agent = VoiceCollectionAgent()
                        result  = v_agent.process_audio_file(audio_file, current_field, st.session_state.language)
                        transcript = result.get("transcript","")
                        value      = result.get("value") or transcript

                        if value:
                            st.session_state.voice_data[fid] = value
                            save_voice_interaction(
                                st.session_state.session_id, fid, question, transcript, value
                            )
                            save_form_field(st.session_state.session_id, fid, value, "voice")
                            st.success(f"✅ Captured: **{value}**")
                            time.sleep(1)
                            st.session_state.voice_index += 1
                            st.rerun()
                        else:
                            st.error("Could not extract a value. Please try again or type the answer.")
                    except Exception as e:
                        st.error(f"Voice processing error: {e}")

    with tab_type:
        typed = st.text_input(f"Type your {label}", key=f"typed_{idx}", placeholder=f"Enter {label}…")
        if st.button("✅ Save & Next", key=f"save_typed_{idx}", use_container_width=True):
            if typed.strip():
                st.session_state.voice_data[fid] = typed.strip()
                try:
                    (_, _, _, _, _, _, _, _, _, _,
                     save_session, save_extracted_entities, save_form_field,
                     save_voice_interaction, save_completed_form) = _import_agents()
                    save_form_field(st.session_state.session_id, fid, typed.strip(), "manual")
                except Exception:
                    pass
                st.session_state.voice_index += 1
                st.rerun()
            else:
                st.warning("Please enter a value.")

    # Skip optional
    if not current_field.get("required", True):
        if st.button("⏭ Skip (optional field)", key=f"skip_{idx}"):
            st.session_state.voice_index += 1
            st.rerun()

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: AI CHAT ASSISTANT (RAG)
# ─────────────────────────────────────────────────────────────────────────────
def page_chat():
    st.markdown('<div class="card-title" style="font-size:1.4rem">💬 AI Chat Assistant</div>', unsafe_allow_html=True)

    st.markdown("""
    <div class="card" style="background:linear-gradient(135deg,#1a2744,#2d3d6e);color:white">
        <b>🤖 CitizenAI Knowledge Assistant</b><br>
        <small>Ask me anything about government certificates, eligibility, required documents, or application process.</small>
    </div>""", unsafe_allow_html=True)

    # Suggested questions
    st.markdown("**💡 Suggested Questions:**")
    suggestions = [
        "What documents are needed for Income Certificate?",
        "Who is eligible for Community Certificate?",
        "How long is a Nativity Certificate valid?",
        "What is the income limit for EWS category?",
        "How many days does it take to get Income Certificate?",
    ]
    cols = st.columns(3)
    for i, q in enumerate(suggestions):
        with cols[i % 3]:
            if st.button(q, key=f"sugg_{i}", use_container_width=True):
                st.session_state.chat_history.append({"role":"user","content":q})
                with st.spinner("🤖 Searching knowledge base…"):
                    try:
                        (_, _, _, _, _, _, _, _, _, RAGEngine, *_) = _import_agents()
                        rag = RAGEngine()
                        answer = rag.answer(q)
                    except Exception as e:
                        answer = f"Sorry, I couldn't retrieve information: {e}"
                st.session_state.chat_history.append({"role":"ai","content":answer})
                st.rerun()

    st.markdown("---")

    # Chat history
    for msg in st.session_state.chat_history:
        if msg["role"] == "user":
            st.markdown(f'<div class="chat-user">👤 {msg["content"]}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="chat-ai">🤖 {msg["content"]}</div>', unsafe_allow_html=True)

    # Input
    user_input = st.chat_input("Ask about any government certificate…")
    if user_input:
        st.session_state.chat_history.append({"role":"user","content":user_input})
        with st.spinner("🤖 Thinking…"):
            try:
                (_, _, _, _, _, _, _, _, _, RAGEngine, *_) = _import_agents()
                rag = RAGEngine()
                answer = rag.answer(user_input)
            except Exception as e:
                answer = f"I encountered an error: {e}"
        st.session_state.chat_history.append({"role":"ai","content":answer})
        st.rerun()

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: VALIDATION
# ─────────────────────────────────────────────────────────────────────────────
def page_validate():
    if not st.session_state.form_config:
        st.warning("Please complete previous steps first.")
        if st.button("← Home"): go("home")
        return

    st.markdown('<div class="card-title" style="font-size:1.4rem">✅ Validation Agent</div>', unsafe_allow_html=True)
    render_step_bar("validate")
    render_agent_pills()

    # Merge all data
    merged = {**st.session_state.mapped_fields, **st.session_state.voice_data, **st.session_state.manual_data}
    st.session_state.final_data = merged

    if not st.session_state.validation_result:
        with st.spinner("🔍 Validation Agent is verifying your data…"):
            try:
                (_, _, _, _, _, _, ValidationAgent, FormCompletionAgent, *_,
                 save_session, save_extracted_entities, save_form_field,
                 save_voice_interaction, save_completed_form) = _import_agents()
                v_agent  = ValidationAgent()
                result   = v_agent.validate(merged, st.session_state.form_config)
                st.session_state.validation_result = result

                # Also run completion agent to clean data
                c_agent = FormCompletionAgent()
                cleaned = c_agent.merge_and_finalize(
                    st.session_state.form_config,
                    st.session_state.mapped_fields,
                    st.session_state.voice_data,
                    st.session_state.manual_data,
                )
                st.session_state.final_data = cleaned
            except Exception as e:
                st.error(f"Validation error: {e}")
                return

    vr = st.session_state.validation_result
    if vr.get("is_valid"):
        st.markdown(f"""
        <div class="card" style="background:linear-gradient(135deg,#dcfce7,#f0fdf4);border:2px solid #86efac">
            <h3 style="color:{GREEN};margin:0">✅ Validation Passed!</h3>
            <p style="color:#166534">All {vr.get('field_count',0)} fields are valid and complete.</p>
        </div>""", unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="card" style="background:#fff7ed;border:2px solid #fed7aa">
            <h3 style="color:{AMBER};margin:0">⚠️ {vr.get('error_count',0)} Issue(s) Found</h3>
            <p style="color:#92400e">Please review and correct the following fields.</p>
        </div>""", unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### 📋 Current Form Data (Editable)")
        fc     = st.session_state.form_config
        edited = {}
        for field in fc.get("required_fields", []):
            fid   = field["id"]
            val   = st.session_state.final_data.get(fid,"")
            err   = vr.get("errors",{}).get(fid,"")
            label = f"{'❌ ' if err else ''}{field['label']}"
            new_val = st.text_input(label, value=str(val) if val else "", key=f"edit_{fid}")
            if new_val != val:
                edited[fid] = new_val
            if err:
                st.caption(f"⚠️ {err}")

        if edited:
            st.session_state.manual_data.update(edited)
            st.session_state.final_data.update(edited)
            st.session_state.validation_result = None  # trigger re-validation

    with col2:
        st.markdown("### 🔍 Validation Details")
        if vr.get("errors"):
            for fid, err in vr["errors"].items():
                label = next((f["label"] for f in fc.get("required_fields",[]) if f["id"] == fid), fid)
                st.error(f"❌ **{label}**: {err}")
        if vr.get("warnings"):
            for fid, warn in vr["warnings"].items():
                label = next((f["label"] for f in fc.get("required_fields",[]) if f["id"] == fid), fid)
                st.warning(f"⚠️ **{label}**: {warn}")
        if vr.get("suggestions"):
            for fid, sug in vr["suggestions"].items():
                label = next((f["label"] for f in fc.get("required_fields",[]) if f["id"] == fid), fid)
                st.info(f"💡 **{label}**: Suggested → {sug}")

    st.markdown("---")
    bc1, bc2 = st.columns(2)
    with bc1:
        if not vr.get("is_valid"):
            if st.button("🔄 Re-validate", use_container_width=True):
                st.session_state.validation_result = None
                st.rerun()
    with bc2:
        label_txt = "▶ Proceed to Preview →" if vr.get("is_valid") else "⚠️ Proceed Anyway →"
        if st.button(label_txt, use_container_width=True):
            go("preview")

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: FINAL PREVIEW
# ─────────────────────────────────────────────────────────────────────────────
def page_preview():
    if not st.session_state.form_config or not st.session_state.final_data:
        st.warning("Please complete previous steps.")
        if st.button("← Home"): go("home")
        return

    st.markdown('<div class="card-title" style="font-size:1.4rem">👁️ Final Form Preview</div>', unsafe_allow_html=True)
    render_step_bar("preview")

    fc   = st.session_state.form_config
    data = st.session_state.final_data

    # Completion report
    try:
        (_, _, _, _, _, _, _, FormCompletionAgent, *_) = _import_agents()
        c_agent = FormCompletionAgent()
        report  = c_agent.generate_completion_report(fc, data)
    except Exception:
        report = {"completion_pct": 100, "is_complete": True, "missing_required": []}

    pct = report.get("completion_pct", 100)
    st.markdown(f"""
    <div class="ai-header">
        <div style="font-size:2rem">📋</div>
        <div style="flex:1">
            <b>{fc.get('form_name','')}</b> — Form Preview<br>
            <small>Issued by: {fc.get('issuing_authority','')} &nbsp;|&nbsp; Completion: {pct}%</small>
        </div>
        <div style="font-size:2rem">{'✅' if report.get('is_complete') else '⚠️'}</div>
    </div>""", unsafe_allow_html=True)

    st.progress(pct / 100)

    # Field preview in groups
    groups = {
        "👤 Personal Information": ["name","father_name","mother_name","dob","gender"],
        "🏠 Contact Information":  ["address","district","state","pin_code","mobile_number"],
        "🪪 Government IDs":       ["aadhaar_number","pan_number","voter_id_number"],
        "📊 Additional Details":   [],   # catch-all
    }
    shown = set()
    for fc_field in fc.get("required_fields", []):
        fid = fc_field["id"]
        found_group = False
        for g_name, g_fields in groups.items():
            if fid in g_fields:
                found_group = True
                break
        if not found_group:
            groups["📊 Additional Details"].append(fid)
        shown.add(fid)

    for g_name, g_fields in groups.items():
        fc_fields_in_group = [f for f in fc.get("required_fields",[]) if f["id"] in g_fields]
        if not fc_fields_in_group:
            continue
        st.markdown(f"#### {g_name}")
        c1, c2 = st.columns(2)
        for i, field in enumerate(fc_fields_in_group):
            fid   = field["id"]
            val   = data.get(fid)
            col   = c1 if i % 2 == 0 else c2
            display_val = val if val else "—"
            if fid == "aadhaar_number" and val and len(str(val)) == 12:
                display_val = f"{val[:4]} {val[4:8]} {val[8:]}"
            if fid == "annual_income" and val:
                try: display_val = f"₹{int(val):,}"
                except: pass
            src   = "📄" if fid in st.session_state.mapped_fields else "🎤"
            color = RED if not val else NAVY
            col.markdown(f"""
            <div class="field-row">
                <div>
                    <div class="field-label">{field['label']}</div>
                    <div class="field-value" style="color:{color}">{display_val}</div>
                </div>
                <span style="font-size:.85rem">{src}</span>
            </div>""", unsafe_allow_html=True)

    if report.get("missing_required"):
        st.warning(f"⚠️ Missing required fields: {', '.join(report['missing_required'])}")

    st.markdown("---")
    if st.button("📄 Generate PDF →", use_container_width=True):
        with st.spinner("📄 PDF Generation Agent is creating your certificate…"):
            try:
                (_, _, _, _, _, _, _, _, PDFGenerationAgent, _,
                 save_session, save_extracted_entities, save_form_field,
                 save_voice_interaction, save_completed_form) = _import_agents()
                pdf_agent  = PDFGenerationAgent()
                pdf_bytes  = pdf_agent.generate_pdf(fc, data)
                st.session_state.pdf_bytes = pdf_bytes
                save_completed_form(st.session_state.session_id, st.session_state.selected_form, data)
                go("download")
            except Exception as e:
                st.error(f"PDF generation error: {e}")
                import traceback; traceback.print_exc()

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: DOWNLOAD PDF
# ─────────────────────────────────────────────────────────────────────────────
def page_download():
    st.markdown('<div class="card-title" style="font-size:1.4rem">📥 Download Your Certificate</div>', unsafe_allow_html=True)
    render_step_bar("download")

    fc   = st.session_state.form_config or {}
    data = st.session_state.final_data  or {}

    st.markdown(f"""
    <div class="card" style="background:linear-gradient(135deg,#dcfce7,#f0fdf4);border:2px solid #86efac;text-align:center">
        <div style="font-size:3rem">🎉</div>
        <h2 style="color:{GREEN};margin:8px 0">Form Completed Successfully!</h2>
        <p style="color:#166534">Your <b>{fc.get('form_name','certificate')}</b> has been generated by CitizenAI.</p>
    </div>""", unsafe_allow_html=True)

    if st.session_state.pdf_bytes:
        fname = f"{fc.get('form_name','certificate').replace(' ','_')}_{st.session_state.session_id[:8]}.pdf"
        st.download_button(
            label="📥 Download PDF Certificate",
            data=st.session_state.pdf_bytes,
            file_name=fname,
            mime="application/pdf",
            use_container_width=True,
        )
        # Inline preview
        b64 = base64.b64encode(st.session_state.pdf_bytes).decode()
        st.markdown(f"""
        <iframe src="data:application/pdf;base64,{b64}" width="100%" height="600px" style="border-radius:12px;border:1px solid #e2e8f0;margin-top:16px"></iframe>
        """, unsafe_allow_html=True)
    else:
        st.info("No PDF generated yet. Go to Preview to generate the PDF.")
        if st.button("← Back to Preview"):
            go("preview")

    st.markdown("---")
    st.markdown("### 📊 Session Summary")
    s1, s2, s3, s4 = st.columns(4)
    doc_fields   = len(st.session_state.mapped_fields)
    voice_fields = len(st.session_state.voice_data)
    total_fields = len(data)
    doc_type     = (st.session_state.document_type or "N/A").replace("_"," ").title()

    for col, icon, val, label in [
        (s1, "📄", doc_type,       "Document Type"),
        (s2, "✅", doc_fields,     "Auto-Filled Fields"),
        (s3, "🎤", voice_fields,   "Voice-Collected"),
        (s4, "📋", total_fields,   "Total Fields"),
    ]:
        col.markdown(f"""
        <div class="card" style="text-align:center;padding:14px">
            <div style="font-size:1.8rem">{icon}</div>
            <div style="font-size:1.6rem;font-weight:800;color:{NAVY}">{val}</div>
            <div style="font-size:.78rem;color:#64748b">{label}</div>
        </div>""", unsafe_allow_html=True)

    if st.button("🔄 Start New Application", use_container_width=True):
        for k, v in DEFAULTS.items():
            st.session_state[k] = v
        st.session_state.session_id = str(uuid.uuid4())
        go("home")

# ─────────────────────────────────────────────────────────────────────────────
# ROUTER
# ─────────────────────────────────────────────────────────────────────────────
page_map = {
    "home":     page_home,
    "select":   page_select,
    "upload":   page_upload,
    "extract":  page_extract,
    "voice":    page_voice,
    "chat":     page_chat,
    "validate": page_validate,
    "preview":  page_preview,
    "download": page_download,
}

page_fn = page_map.get(st.session_state.page, page_home)
page_fn()
