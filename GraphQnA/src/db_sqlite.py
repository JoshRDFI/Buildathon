from __future__ import annotations

import json
import os
import sqlite3
from typing import Any, Dict, List, Optional

DB_PATH = os.getenv("DB_PATH", "gqa.db")

DDL = """
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;
CREATE TABLE IF NOT EXISTS docs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    corpus_id TEXT NOT NULL,
    uri TEXT NOT NULL,
    title TEXT,
    media_type TEXT,
    bytes INTEGER,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id INTEGER NOT NULL,
    ordinal INTEGER NOT NULL,
    text TEXT NOT NULL,
    FOREIGN KEY(doc_id) REFERENCES docs(id)
);
CREATE TABLE IF NOT EXISTS vectors (
    id INTEGER PRIMARY KEY,
    corpus_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    embedding TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_docs_corpus ON docs(corpus_id);
CREATE INDEX IF NOT EXISTS idx_chunks_doc ON chunks(doc_id);
CREATE INDEX IF NOT EXISTS idx_vectors_corpus_kind ON vectors(corpus_id, kind);
"""


def connect() -> sqlite3.Connection:
    """Create and configure a database connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """Initialize the database schema."""
    conn.executescript(DDL)
    conn.commit()


def insert_doc(conn: sqlite3.Connection, doc_data: Dict[str, Any]) -> int:
    """Insert a document and return its ID."""
    cur = conn.execute(
        """INSERT INTO docs(corpus_id, uri, title, media_type, bytes, created_at) 
           VALUES(?, ?, ?, ?, ?, datetime('now'))""",
        (
            doc_data["corpus_id"],
            doc_data["uri"],
            doc_data.get("title"),
            doc_data.get("media_type", "text/plain"),
            doc_data.get("bytes", 0),
        ),
    )
    return cur.lastrowid


def insert_chunks(conn: sqlite3.Connection, doc_id: int, chunks: List[str]) -> None:
    """Insert chunks for a document."""
    conn.executemany(
        "INSERT INTO chunks(doc_id, ordinal, text) VALUES(?, ?, ?)",
        [(doc_id, i, chunk) for i, chunk in enumerate(chunks)],
    )


def upsert_vector(
    conn: sqlite3.Connection, row_id: int, corpus_id: str, kind: str, emb: List[float]
) -> None:
    """Insert or update a vector embedding."""
    conn.execute(
        """INSERT INTO vectors(id, corpus_id, kind, embedding) 
           VALUES(?, ?, ?, ?) 
           ON CONFLICT(id) DO UPDATE SET 
           corpus_id=excluded.corpus_id, 
           kind=excluded.kind, 
           embedding=excluded.embedding""",
        (row_id, corpus_id, kind, json.dumps(emb)),
    )


def get_chunk_by_id(conn: sqlite3.Connection, chunk_id: int) -> Optional[sqlite3.Row]:
    """Get a chunk by its ID."""
    return conn.execute(
        """SELECT c.*, d.uri, d.title 
           FROM chunks c 
           JOIN docs d ON c.doc_id = d.id 
           WHERE c.id = ?""",
        (chunk_id,),
    ).fetchone()


def get_chunks_by_doc_id(conn: sqlite3.Connection, doc_id: int) -> List[sqlite3.Row]:
    """Get all chunks for a document."""
    return conn.execute(
        "SELECT * FROM chunks WHERE doc_id = ? ORDER BY ordinal",
        (doc_id,),
    ).fetchall()


def get_docs_by_corpus(conn: sqlite3.Connection, corpus_id: str) -> List[sqlite3.Row]:
    """Get all documents in a corpus."""
    return conn.execute(
        "SELECT * FROM docs WHERE corpus_id = ? ORDER BY created_at",
        (corpus_id,),
    ).fetchall()


def get_vectors_by_corpus_kind(
    conn: sqlite3.Connection, corpus_id: str, kind: str
) -> List[sqlite3.Row]:
    """Get all vectors for a corpus and kind."""
    return conn.execute(
        "SELECT * FROM vectors WHERE corpus_id = ? AND kind = ?",
        (corpus_id, kind),
    ).fetchall()


def delete_corpus(conn: sqlite3.Connection, corpus_id: str) -> None:
    """Delete all data for a corpus."""
    conn.execute("DELETE FROM vectors WHERE corpus_id = ?", (corpus_id,))
    conn.execute("DELETE FROM chunks WHERE doc_id IN (SELECT id FROM docs WHERE corpus_id = ?)", (corpus_id,))
    conn.execute("DELETE FROM docs WHERE corpus_id = ?", (corpus_id,))
    conn.commit()
