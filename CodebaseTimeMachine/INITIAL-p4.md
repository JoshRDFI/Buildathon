# Codebase Time Machine — INITIAL.md (SQLite Edition)

**Goal:** Navigate any codebase through time, understand feature/architecture evolution, and answer “why” questions with commit-grounded evidence — using **SQLite3** plus **FAISS (optional) or NumPy** for vector search. Runs locally and on Replit.

----

## Core Features
- Repo ingest & mining via PyDriller; full DAG walk, rename detection.
- Semantic timeline: commit/roll-up summaries; vectors stored in SQLite.
- Why/How Q&A with evidence-linked commits.
- Visuals: ownership, complexity (Lizard), churn/coupling, release map.
- Link commits to issues/PRs (optional GitHub/Jira tokens).

## Architecture
1) **Indexer** → mine git, compute complexity, embed commit text, persist to SQLite.
2) **Retriever** → hybrid search (keyword+vector), filters.
3) **Reasoner** → structured prompts with citations (commit hash/date/file).
4) **Frontend (Streamlit)** → timeline, charts, commit viewer.

## Tech Stack
- Python 3.12 + uv
- SQLite3 file DB (`ctm.db`)
- Vector search: FAISS (`faiss-cpu`) if available; fallback NumPy cosine
- PyDriller, Lizard, Streamlit, OpenAI embeddings (`text-embedding-3-small`)

## SQLite Schema (summary)
Tables: `repos`, `commits`, `commit_files`, `summaries`, `vectors` (embedding JSON). Enable WAL.

## Example Code

### `src/ctm/db.py`
```python
from __future__ import annotations
import os, sqlite3, json
from typing import Iterable

DB_PATH = os.getenv('DB_PATH', 'ctm.db')
DDL = '''
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;
CREATE TABLE IF NOT EXISTS repos (
  id TEXT PRIMARY KEY, remote_url TEXT, default_branch TEXT, last_indexed_at TEXT
);
CREATE TABLE IF NOT EXISTS commits (
  id TEXT PRIMARY KEY, repo_id TEXT NOT NULL, author_name TEXT, author_email TEXT,
  authored_date TEXT, committed_date TEXT, message TEXT, insertions INTEGER, deletions INTEGER
);
CREATE TABLE IF NOT EXISTS commit_files (
  commit_id TEXT NOT NULL, path TEXT NOT NULL, change_type TEXT, lines_added INTEGER, lines_deleted INTEGER
);
CREATE TABLE IF NOT EXISTS summaries (
  id TEXT PRIMARY KEY, repo_id TEXT NOT NULL, level TEXT NOT NULL, text TEXT, topics TEXT
);
CREATE TABLE IF NOT EXISTS vectors (
  id TEXT PRIMARY KEY, repo_id TEXT NOT NULL, kind TEXT NOT NULL, text TEXT, embedding TEXT
);
'''

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(conn):
    conn.executescript(DDL); conn.commit()

def upsert_commit(conn, doc: dict):
    conn.execute('''
      INSERT INTO commits (id, repo_id, author_name, author_email, authored_date, committed_date, message, insertions, deletions)
      VALUES (:id, :repo_id, :author_name, :author_email, :authored_date, :committed_date, :message, :insertions, :deletions)
      ON CONFLICT(id) DO UPDATE SET
        repo_id=excluded.repo_id, author_name=excluded.author_name, author_email=excluded.author_email,
        authored_date=excluded.authored_date, committed_date=excluded.committed_date, message=excluded.message,
        insertions=excluded.insertions, deletions=excluded.deletions
    ''', doc)

def upsert_commit_files(conn, commit_id: str, files: Iterable[dict]):
    conn.execute('DELETE FROM commit_files WHERE commit_id=?', (commit_id,))
    conn.executemany('''
      INSERT INTO commit_files (commit_id, path, change_type, lines_added, lines_deleted)
      VALUES (:commit_id, :path, :change_type, :lines_added, :lines_deleted)
    ''', [{**f, 'commit_id': commit_id} for f in files])

def upsert_vector(conn, meta: dict, embedding: list[float]):
    conn.execute('''
      INSERT INTO vectors (id, repo_id, kind, text, embedding)
      VALUES (:id, :repo_id, :kind, :text, :embedding)
      ON CONFLICT(id) DO UPDATE SET repo_id=excluded.repo_id, kind=excluded.kind, text=excluded.text, embedding=excluded.embedding
    ''', {**meta, 'embedding': json.dumps(embedding)})
```

### `src/ctm/embeddings.py`
```python
from __future__ import annotations
import os, math
from typing import List
from openai import OpenAI

def cosine(a: List[float], b: List[float]) -> float:
    num = sum(x*y for x,y in zip(a,b))
    da = math.sqrt(sum(x*x for x in a)); db = math.sqrt(sum(y*y for y in b))
    return 0.0 if da == 0 or db == 0 else num/(da*db)

def get_client() -> OpenAI:
    return OpenAI(api_key=os.environ.get('OPENAI_API_KEY'))

def embed_chunks(chunks: list[str], model: str | None = None) -> list[list[float]]:
    model = model or os.environ.get('MODEL_EMBEDDINGS', 'text-embedding-3-small')
    client = get_client()
    resp = client.embeddings.create(model=model, input=chunks)
    return [d.embedding for d in resp.data]
```

### `src/ctm/vsearch.py`
```python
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
```

### `src/ctm/index_repo.py`
```python
from __future__ import annotations
import os, tempfile, subprocess
from pydriller import Repository
from ctm.embeddings import embed_chunks
from ctm.db import connect, init_db, upsert_commit, upsert_commit_files, upsert_vector

def clone_if_needed(repo_url: str, dest: str):
    if os.path.exists(os.path.join(dest, '.git')): return
    subprocess.check_call(['git', 'clone', '--no-tags', '--progress', repo_url, dest])

def iter_commits(repo_path: str):
    yield from Repository(path_to_repo=repo_path, only_no_merge=False).traverse_commits()

def index_repo(repo_url: str, repo_id: str | None = None):
    repo_id = repo_id or os.path.basename(repo_url).removesuffix('.git')
    with tempfile.TemporaryDirectory() as tmp:
        repo_path = os.path.join(tmp, repo_id)
        clone_if_needed(repo_url, repo_path)
        conn = connect(); init_db(conn)
        to_texts, to_meta = [], []
        for c in iter_commits(repo_path):
            doc = {
                'id': c.hash, 'repo_id': repo_id,
                'author_name': c.author.name, 'author_email': c.author.email,
                'authored_date': c.author_date.isoformat(), 'committed_date': c.committer_date.isoformat(),
                'message': c.msg, 'insertions': c.insertions, 'deletions': c.deletions,
            }
            upsert_commit(conn, doc)
            files = [{
                'path': m.new_path or m.old_path, 'change_type': m.change_type.name,
                'lines_added': m.added, 'lines_deleted': m.deleted,
            } for m in c.modified_files]
            upsert_commit_files(conn, c.hash, files)
            top_paths = [f['path'] for f in files[:5] if f['path']]
            text = f"{c.msg}\nFiles: " + ', '.join(top_paths)
            to_texts.append(text)
            to_meta.append({'id': c.hash, 'repo_id': repo_id, 'kind': 'commit', 'text': text})
        conn.commit()
        B = 256
        for i in range(0, len(to_texts), B):
            vecs = embed_chunks(to_texts[i:i+B])
            for meta, emb in zip(to_meta[i:i+B], vecs):
                upsert_vector(conn, meta, emb)
        conn.commit()

if __name__ == '__main__':
    import sys
    if len(sys.argv) < 2:
        print('Usage: python -m ctm.index_repo <repo_url> [repo_id]'); raise SystemExit(2)
    index_repo(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
```

### `app.py` (Streamlit)
```python
import os, datetime
import streamlit as st
from ctm.embeddings import embed_chunks
from ctm.db import connect, init_db
from ctm.vsearch import search_vectors

st.set_page_config(page_title='Codebase Time Machine', layout='wide')
st.title('🕰️ Codebase Time Machine (SQLite)')

DB_PATH = os.getenv('DB_PATH', 'ctm.db')
st.caption(f'DB: {DB_PATH}')
conn = connect(); init_db(conn)

repo_id = st.text_input('Repo ID (e.g., owner/name or local-id)', '')
query = st.text_input("Ask a question (e.g., 'How did auth evolve?')", '')

col1, col2 = st.columns(2)
with col1:
    date_from = st.date_input('From', datetime.date(2000,1,1))
with col2:
    date_to = st.date_input('To', datetime.date.today())

if st.button('Search') and repo_id and query:
    qvec = embed_chunks([query])[0]
    top = search_vectors(conn, repo_id=repo_id, kind='commit', qvec=qvec, topk=25)
    st.subheader('Relevant Commits')
    for cid, score in top:
        row = conn.execute('SELECT * FROM commits WHERE id=?', (cid,)).fetchone()
        if not row: continue
        msg_first = (row['message'] or '').splitlines()[0]
        st.markdown(f"**{cid[:7]}** — {msg_first}")
        st.caption(f"{row['committed_date']} • {row['author_name']} • score={score:.3f}")
        with st.expander('Files & Stats'):
            files = conn.execute('SELECT path, change_type, lines_added, lines_deleted FROM commit_files WHERE commit_id=?', (cid,)).fetchall()
            st.json({'files': [dict(x) for x in files], 'stats': {'insertions': row['insertions'], 'deletions': row['deletions']}})
```
