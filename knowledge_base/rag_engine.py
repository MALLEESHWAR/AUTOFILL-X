"""
CitizenAI RAG Engine
Knowledge base for government form guidelines using ChromaDB + LangChain.
"""

import os
import json
from utils.llm_client import get_llm_response


# Knowledge base documents
KNOWLEDGE_DOCS = {
    "income_certificate": """
Income Certificate - Complete Guide

What is an Income Certificate?
An Income Certificate is an official document issued by the Revenue Department that certifies the annual income of a citizen and their family.

Who Issues It?
- Tahsildar / Revenue Divisional Officer
- District Collector Office
- Mandal Revenue Officer (MRO)

Documents Required:
1. Aadhaar Card (mandatory)
2. Ration Card or BPL Card
3. Bank passbook/statements
4. Salary certificate from employer (for salaried employees)
5. Self-declaration affidavit
6. Caste certificate (if applicable)
7. Voter ID or Passport (additional ID proof)

Eligibility:
- All Indian citizens can apply
- Farmers, laborers, self-employed individuals
- Families below or above poverty line
- Students applying for scholarship

Uses of Income Certificate:
- Educational scholarships and fee concessions
- Government job reservations (EWS)
- Welfare scheme benefits
- Subsidized housing (Pradhan Mantri Awas Yojana)
- Ration card upgrades
- Legal aid services

Validity:
- Typically valid for 1 year
- Some states issue permanent certificates

Annual Income Categories:
- BPL (Below Poverty Line): Below ₹1,00,000
- EWS (Economically Weaker Section): Up to ₹8,00,000
- OBC (Non-creamy layer): Up to ₹8,00,000

Application Process:
1. Visit the Tahsildar office or apply online at state e-Seva portal
2. Submit application with required documents
3. Village Administrative Officer (VAO) verifies the application
4. Revenue Inspector conducts field inquiry
5. Tahsildar issues certificate within 7-30 days
""",

    "community_certificate": """
Community Certificate - Complete Guide

What is a Community Certificate?
A Community Certificate (also called Caste Certificate) officially certifies a person's community/caste category for purposes of reservation and welfare benefits.

Categories Covered:
- SC (Scheduled Caste)
- ST (Scheduled Tribe)
- OBC (Other Backward Classes)
- MBC (Most Backward Classes)
- BC (Backward Classes)
- DNT (De-notified Tribes)

Who Issues It?
- Revenue Department / Tahsildar
- District Backward Classes Welfare Officer
- Social Welfare Department

Documents Required:
1. Aadhaar Card
2. Birth Certificate
3. Community certificate of parents (if available)
4. School Transfer Certificate (TC) mentioning community
5. Ration Card
6. Old community certificates from family
7. Village Administrative Officer (VAO) certificate

Eligibility:
- Persons belonging to notified SC/ST/OBC communities
- Must produce proof of community from school records or family records

Uses of Community Certificate:
- Educational reservations and scholarships
- Government job reservations
- Welfare scheme benefits
- Fee concessions in educational institutions
- OBC/SC/ST category seats in professional courses

Verification Process:
- VAO (Village Administrative Officer) verifies community status
- Revenue Inspector may conduct field inquiry
- Tahsildar issues the certificate after verification

Validity:
- Permanent (lifetime) in most states
- Some institutions may require recently issued certificates

Important Notes:
- False claims of community status is a criminal offense
- Certificate is non-transferable
- Married women can use husband's community or father's community certificate
""",

    "nativity_certificate": """
Nativity Certificate - Complete Guide

What is a Nativity Certificate?
A Nativity Certificate proves that a citizen belongs to a particular state/district and has been residing there for a specified period.

Who Issues It?
- Revenue Department / Tahsildar
- Village Administrative Officer
- District Collector

Documents Required:
1. Aadhaar Card (current address)
2. Ration Card with address
3. Voter ID (address proof)
4. Birth Certificate
5. School Transfer Certificate
6. Electricity/Water bill (address proof)
7. Passport (if applicable)

Eligibility:
- Citizens residing in the state for minimum 10-15 years (varies by state)
- Persons born in the state
- Persons whose parents are natives of the state

Uses of Nativity Certificate:
- State government job applications (domicile requirement)
- Professional education college admissions (state quota)
- State-specific welfare schemes
- State-reserved seats in educational institutions
- Municipal corporation services

Residence Requirements:
- Tamil Nadu: Minimum 5 years of continuous residence
- Andhra Pradesh: Minimum 10 years
- Other states: Usually 10-15 years

Important Notes:
- Shows place of birth and permanent residence
- Required for state-level job examinations
- Must be renewed periodically in some states
- Different from domicile certificate in some states

Application Process:
1. Submit application at Tahsildar office
2. Attach all required documents
3. VAO verification of residence
4. Revenue Inspector inquiry
5. Certificate issued within 7-15 working days
"""
}

KNOWLEDGE_DOCS["pension_application"] = """
Old Age Pension Application (NSAP) - Complete Guide

What is Old Age Pension?
The Old Age Pension is a monthly financial assistance provided to senior citizens under the National Social Assistance Programme (NSAP) by the Government of India.

Who is Eligible?
- Citizens aged 60 years and above
- Belonging to BPL (Below Poverty Line) households
- Annual income below ₹2,00,000
- Indian citizen residing in the state for minimum 5 years

Who Issues It?
- Social Welfare Department
- District Collector / District Social Welfare Officer
- Gram Panchayat (for village applicants)

Documents Required:
1. Aadhaar Card (mandatory)
2. Age proof (Birth Certificate / School TC / Aadhaar)
3. BPL Ration Card
4. Income Certificate (below poverty line)
5. Bank passbook (for direct benefit transfer)
6. Passport-size photograph
7. Voter ID or any other residence proof

Monthly Pension Amount:
- Central share: ₹200 per month (for ages 60-79)
- Central share: ₹500 per month (for ages 80+)
- State top-up: varies by state (e.g., Tamil Nadu pays ₹1,000/month total)

Application Process:
1. Submit application at Gram Panchayat / Municipality office
2. Attach all required documents
3. Revenue official conducts field inquiry
4. Social welfare officer approves the application
5. Pension credited directly to bank account monthly

Important Notes:
- Pension is credited directly to the bank account (DBT)
- Application must be renewed every 5 years in some states
- Death of beneficiary must be reported to stop pension
- Pension amount may vary by state
"""

RAG_ANSWER_PROMPT = """You are a helpful CitizenAI assistant specializing in Indian government forms and certificates.

Use this knowledge base information to answer the user's question:

KNOWLEDGE BASE:
{context}

User Question: {question}

Provide a helpful, accurate, and friendly answer. Be specific and practical.
If the information is not in the knowledge base, say so and suggest contacting the local Tahsildar office.
Format your response clearly with bullet points where appropriate.
"""


class RAGEngine:
    """Simple RAG engine using in-memory ChromaDB or direct search."""
    
    def __init__(self):
        self.name = "RAG Knowledge Engine"
        self.chroma_available = False
        self.collection = None
        self._try_initialize_chroma()
    
    def _try_initialize_chroma(self):
        """Try to initialize ChromaDB."""
        try:
            import chromadb
            
            client = chromadb.Client()
            self.collection = client.get_or_create_collection("citizenai_knowledge")
            
            # Add documents if collection is empty
            if self.collection.count() == 0:
                self._populate_knowledge_base()
            
            self.chroma_available = True
            print(f"[{self.name}] ChromaDB initialized successfully")
        except ImportError:
            print(f"[{self.name}] ChromaDB not available, using keyword search")
        except Exception as e:
            print(f"[{self.name}] ChromaDB init error: {e}, using keyword search")
    
    def _populate_knowledge_base(self):
        """Add knowledge documents to ChromaDB."""
        if not self.collection:
            return
        
        documents = []
        ids = []
        metadatas = []
        
        for doc_id, content in KNOWLEDGE_DOCS.items():
            # Split into chunks
            chunks = self._chunk_text(content, chunk_size=500)
            for i, chunk in enumerate(chunks):
                chunk_id = f"{doc_id}_chunk_{i}"
                documents.append(chunk)
                ids.append(chunk_id)
                metadatas.append({"source": doc_id, "chunk": i})
        
        self.collection.add(
            documents=documents,
            ids=ids,
            metadatas=metadatas
        )
        print(f"[{self.name}] Added {len(documents)} chunks to knowledge base")
    
    def _chunk_text(self, text: str, chunk_size: int = 500) -> list:
        """Split text into chunks."""
        words = text.split()
        chunks = []
        
        for i in range(0, len(words), chunk_size):
            chunk = " ".join(words[i:i + chunk_size])
            chunks.append(chunk)
        
        return chunks
    
    def search(self, query: str, top_k: int = 3) -> list:
        """Search knowledge base for relevant content."""
        if self.chroma_available and self.collection:
            try:
                results = self.collection.query(
                    query_texts=[query],
                    n_results=top_k
                )
                
                contexts = []
                if results and results.get("documents") and results["documents"][0]:
                    for doc, metadata in zip(results["documents"][0], results["metadatas"][0]):
                        contexts.append({
                            "content": doc,
                            "source": metadata.get("source", "unknown")
                        })
                return contexts
            except Exception as e:
                print(f"ChromaDB search error: {e}")
        
        # Fallback: keyword search
        return self._keyword_search(query)
    
    def _keyword_search(self, query: str) -> list:
        """Simple keyword-based search."""
        query_lower = query.lower()
        results = []
        
        # Determine which docs are relevant
        relevance = {}
        for doc_id, content in KNOWLEDGE_DOCS.items():
            score = 0
            content_lower = content.lower()
            
            # Score by keyword matches
            keywords = query_lower.split()
            for kw in keywords:
                if len(kw) > 3:
                    score += content_lower.count(kw)
            
            # Boost if doc name appears in query
            if doc_id.replace("_", " ") in query_lower:
                score += 10
            
            relevance[doc_id] = score
        
        # Sort by relevance
        sorted_docs = sorted(relevance.items(), key=lambda x: x[1], reverse=True)
        
        for doc_id, score in sorted_docs[:2]:
            if score > 0:
                results.append({
                    "content": KNOWLEDGE_DOCS[doc_id][:1000],
                    "source": doc_id
                })
        
        return results
    
    def answer(self, question: str) -> str:
        """Answer a question using RAG."""
        print(f"[{self.name}] Answering: {question}")

        contexts = self.search(question, top_k=3)

        if not contexts:
            return (
                "I don't have specific information about that. "
                "Please contact your local Tahsildar / Revenue office for accurate guidance."
            )

        context_str = "\n\n---\n\n".join([c["content"] for c in contexts])

        # Try LLM answer
        import os
        if os.getenv("GEMINI_API_KEY") or os.getenv("OPENAI_API_KEY"):
            prompt = RAG_ANSWER_PROMPT.format(context=context_str, question=question)
            response = get_llm_response(prompt)
            if response and "No API key configured" not in response:
                return response

        # Fallback: return the most relevant knowledge chunk directly
        best = contexts[0]["content"]
        source_label = contexts[0]["source"].replace("_", " ").title()
        return (
            f"**From CitizenAI Knowledge Base — {source_label}**\n\n"
            + best[:1200]
            + ("\n\n*(For more details, visit your local Tahsildar / Revenue office.)*" if len(best) > 1200 else "")
        )
    
    def get_form_requirements(self, form_type: str) -> str:
        """Get requirements for a specific form type."""
        doc_key_map = {
            "income_cert": "income_certificate",
            "community_cert": "community_certificate",
            "nativity_cert": "nativity_certificate"
        }
        
        doc_key = doc_key_map.get(form_type)
        if doc_key and doc_key in KNOWLEDGE_DOCS:
            return KNOWLEDGE_DOCS[doc_key]
        
        return "Information not available for this form type."
