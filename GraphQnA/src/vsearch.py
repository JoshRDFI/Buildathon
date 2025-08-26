from __future__ import annotations

import json
from typing import List, Tuple

import numpy as np
import sqlite3

try:
    import faiss  # type: ignore
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False


def _vector_from_json(s: str) -> np.ndarray:
    """Convert JSON string to numpy array."""
    return np.array(json.loads(s), dtype="float32")


def topk_for_query(
    conn: sqlite3.Connection, corpus_id: str, query_vector: List[float], k: int = 20
) -> List[Tuple[int, float]]:
    """Find top-k most similar vectors for a query vector."""
    rows = conn.execute(
        "SELECT id, embedding FROM vectors WHERE corpus_id = ? AND kind = ?",
        (corpus_id, "chunk"),
    ).fetchall()
    
    if not rows:
        return []
    
    if FAISS_AVAILABLE:
        return _search_faiss(rows, query_vector, k)
    else:
        return _search_numpy(rows, query_vector, k)


def _search_faiss(
    rows: List[sqlite3.Row], query_vector: List[float], k: int
) -> List[Tuple[int, float]]:
    """Search using FAISS for better performance."""
    # Prepare vectors
    X = np.vstack([_vector_from_json(row["embedding"]) for row in rows])
    faiss.normalize_L2(X)
    
    # Prepare query
    q = np.array([query_vector], dtype="float32")
    faiss.normalize_L2(q)
    
    # Create and search index
    index = faiss.IndexFlatIP(X.shape[1])
    index.add(X)
    
    D, I = index.search(q, min(k, len(rows)))
    
    return [(rows[i]["id"], float(D[0][j])) for j, i in enumerate(I[0])]


def _search_numpy(
    rows: List[sqlite3.Row], query_vector: List[float], k: int
) -> List[Tuple[int, float]]:
    """Search using NumPy dot product (fallback when FAISS not available)."""
    q = np.array(query_vector, dtype="float32")
    q_norm = q / (np.linalg.norm(q) + 1e-9)
    
    scored = []
    for row in rows:
        v = _vector_from_json(row["embedding"])
        v_norm = v / (np.linalg.norm(v) + 1e-9)
        score = float(np.dot(q_norm, v_norm))
        scored.append((row["id"], score))
    
    # Sort by score (descending) and return top-k
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:k]


def batch_similarity(
    vectors1: List[List[float]], vectors2: List[List[float]]
) -> np.ndarray:
    """Compute similarity matrix between two sets of vectors."""
    if not vectors1 or not vectors2:
        return np.array([])
    
    v1 = np.array(vectors1, dtype="float32")
    v2 = np.array(vectors2, dtype="float32")
    
    # Normalize vectors
    v1_norm = v1 / (np.linalg.norm(v1, axis=1, keepdims=True) + 1e-9)
    v2_norm = v2 / (np.linalg.norm(v2, axis=1, keepdims=True) + 1e-9)
    
    # Compute cosine similarity
    return np.dot(v1_norm, v2_norm.T)
