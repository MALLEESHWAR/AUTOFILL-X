"""
CitizenAI Database Manager
Handles SQLite storage for sessions, extracted data, and form submissions.
"""

import sqlite3
import json
import os
from datetime import datetime


DB_PATH = os.path.join(os.path.dirname(__file__), "citizenai.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():
    """Create all tables if they don't exist."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT UNIQUE NOT NULL,
            form_type TEXT NOT NULL,
            status TEXT DEFAULT 'in_progress',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS extracted_entities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            document_type TEXT,
            raw_ocr_text TEXT,
            extracted_json TEXT,
            confidence_score REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES sessions(session_id)
        );

        CREATE TABLE IF NOT EXISTS form_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            field_id TEXT NOT NULL,
            field_value TEXT,
            source TEXT,
            validated INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES sessions(session_id)
        );

        CREATE TABLE IF NOT EXISTS voice_interactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            field_id TEXT NOT NULL,
            question_asked TEXT,
            user_response TEXT,
            extracted_value TEXT,
            language TEXT DEFAULT 'en',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES sessions(session_id)
        );

        CREATE TABLE IF NOT EXISTS completed_forms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            form_type TEXT NOT NULL,
            form_data_json TEXT,
            pdf_path TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES sessions(session_id)
        );
    """)

    conn.commit()
    conn.close()


def save_session(session_id: str, form_type: str) -> bool:
    conn = get_connection()
    try:
        conn.execute(
            "INSERT OR REPLACE INTO sessions (session_id, form_type, updated_at) VALUES (?, ?, ?)",
            (session_id, form_type, datetime.now())
        )
        conn.commit()
        return True
    except Exception as e:
        print(f"DB Error saving session: {e}")
        return False
    finally:
        conn.close()


def save_extracted_entities(session_id: str, doc_type: str, raw_text: str, entities: dict, confidence: float = 0.9):
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO extracted_entities 
               (session_id, document_type, raw_ocr_text, extracted_json, confidence_score)
               VALUES (?, ?, ?, ?, ?)""",
            (session_id, doc_type, raw_text, json.dumps(entities), confidence)
        )
        conn.commit()
    except Exception as e:
        print(f"DB Error saving entities: {e}")
    finally:
        conn.close()


def save_form_field(session_id: str, field_id: str, value: str, source: str = "document"):
    conn = get_connection()
    try:
        conn.execute(
            """INSERT OR REPLACE INTO form_data (session_id, field_id, field_value, source)
               VALUES (?, ?, ?, ?)""",
            (session_id, field_id, str(value), source)
        )
        conn.commit()
    except Exception as e:
        print(f"DB Error saving field: {e}")
    finally:
        conn.close()


def get_form_data(session_id: str) -> dict:
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT field_id, field_value, source FROM form_data WHERE session_id = ?",
            (session_id,)
        ).fetchall()
        return {row["field_id"]: {"value": row["field_value"], "source": row["source"]} for row in rows}
    except Exception as e:
        print(f"DB Error getting form data: {e}")
        return {}
    finally:
        conn.close()


def save_voice_interaction(session_id: str, field_id: str, question: str, response: str, extracted: str, lang: str = "en"):
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO voice_interactions 
               (session_id, field_id, question_asked, user_response, extracted_value, language)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (session_id, field_id, question, response, extracted, lang)
        )
        conn.commit()
    except Exception as e:
        print(f"DB Error saving voice interaction: {e}")
    finally:
        conn.close()


def save_completed_form(session_id: str, form_type: str, form_data: dict, pdf_path: str = None):
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO completed_forms (session_id, form_type, form_data_json, pdf_path)
               VALUES (?, ?, ?, ?)""",
            (session_id, form_type, json.dumps(form_data), pdf_path)
        )
        conn.execute(
            "UPDATE sessions SET status = 'completed', updated_at = ? WHERE session_id = ?",
            (datetime.now(), session_id)
        )
        conn.commit()
    except Exception as e:
        print(f"DB Error saving completed form: {e}")
    finally:
        conn.close()


# Initialize DB on import
initialize_database()
