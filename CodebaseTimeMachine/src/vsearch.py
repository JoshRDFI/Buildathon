from __future__ import annotations
import json, sqlite3
from typing import List, Tuple
import numpy as np
try:
    import faiss  # type: ignore
except Exception:
    faiss = None

def _to_vec(s: str) -> np.ndarray:
    import json
    return np.array(json.loads(s), dtype='float32')

def search_vectors(conn: sqlite3.Connection, repo_id: str, kind: str, qvec: List[float], topk: int = 25) -> List[Tuple[str, float]]:
    rows = conn.execute('SELECT id, embedding FROM vectors WHERE repo_id=? AND kind=?', (repo_id, kind)).fetchall()
    if not rows: return []
    if faiss:
        vecs = [_to_vec(r['embedding']) for r in rows]
        d = len(vecs[0]); X = np.vstack(vecs)
        faiss.normalize_L2(X)
        index = faiss.IndexFlatIP(d); index.add(X)
        q = np.array([qvec], dtype='float32'); faiss.normalize_L2(q)
        D, I = index.search(q, min(topk, len(rows)))
        return [(rows[i]['id'], float(D[0][j])) for j, i in enumerate(I[0])]
    # NumPy fallback
    q = np.array(qvec, dtype='float32'); q /= (np.linalg.norm(q)+1e-9)
    scored = []
    for r in rows:
        v = _to_vec(r['embedding']); v /= (np.linalg.norm(v)+1e-9)
        scored.append((r['id'], float(np.dot(q, v))))
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:topk]
