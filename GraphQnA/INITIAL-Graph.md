# Universal Knowledge‑Graph Builder — INITIAL.md (SQLite + Neo4j)

**Goal:** Convert a small document archive (TXT files and URLs, ≤100 MB total) into an interactive knowledge graph with natural‑language Q&A. Storage uses **SQLite3** (documents + embeddings) with **FAISS (optional)/NumPy** for vector search; graph data lives in **Neo4j** (connection url, username, and password are available in .env). Runs locally and on Replit. OpenAI API key is available for connections neceessary for extraction, etc. 'uv' is to be used as the venv process. 

You are already in the proper directory, all subdirectories can be created here - i.e. 'src', not 'src/graph'.

---

## Core Features
- **Ingest** TXT files from a directory and fetch web pages from a list of URLs.
- **Chunk & embed** text; store metadata + vectors in SQLite.
- **Extract concepts & relations** (LLM‑assisted triples) and load into **Neo4j**.
- **Interactive graph viz** (node/edge) and filters by concept/type.
- **NL Q&A** over the corpus: hybrid retrieval (vectors + graph neighborhood) → response with citations.

## Architecture
1. **Ingestor**: reads TXT/URLs → cleans HTML → splits into chunks → embeddings → SQLite.
2. **Triple Builder**: uses LLM to extract `(subject, predicate, object)` + canonical concepts → writes to Neo4j.
3. **Retriever**: vector search in SQLite (FAISS if available; NumPy fallback) + Cypher neighborhood expansion.
4. **Reasoner**: composes answer with evidence snippets and graph context; includes citations.
5. **Frontend (Streamlit)**: upload/URL list, run ingest, browse/zoom graph, ask questions, see sources.

## Tech Stack
- **Python 3.12** + **uv**
- **SQLite3** for docs, chunks, embeddings; **FAISS** optional, **NumPy** fallback
- **Neo4j** (local or Aura) via `neo4j` Python driver
- **LLM/Embeddings**: OpenAI (`text-embedding-3-small` for vectors; economical chat model for extraction/Q&A)
- **HTTP & parsing**: `httpx`, `beautifulsoup4`
- **UI**: Streamlit + PyVis (graph), Plotly (metrics)

## Data Model
**SQLite (file: `gqa.db`)**

```sql
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;
CREATE TABLE IF NOT EXISTS docs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  corpus_id TEXT NOT NULL,
  uri TEXT NOT NULL,          -- file path or URL
  title TEXT,
  media_type TEXT,            -- text/plain, text/html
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
  kind TEXT NOT NULL,         -- 'chunk'
  embedding TEXT NOT NULL     -- JSON float32 list
);
```

**Neo4j (graph)**

- Nodes: `:Concept {id, name, kind}`; optional `:Document {id, uri, title}`
- Rels: `(:Concept)-[:REL {type, confidence}]->(:Concept)`; `(:Concept)-[:MENTIONS {doc_id, chunk_id}]->(:Document)`

## Example Code (key modules)
> Paths assume `src/gqa/`. Snippets are production‑minded but concise.

### `src/gqa/db_sqlite.py`
```python
from __future__ import annotations
import os, sqlite3, json
DB_PATH = os.getenv('DB_PATH', 'gqa.db')
DDL='''
PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;
CREATE TABLE IF NOT EXISTS docs (
 id INTEGER PRIMARY KEY AUTOINCREMENT, corpus_id TEXT, uri TEXT, title TEXT, media_type TEXT, bytes INTEGER, created_at TEXT);
CREATE TABLE IF NOT EXISTS chunks (
 id INTEGER PRIMARY KEY AUTOINCREMENT, doc_id INTEGER, ordinal INTEGER, text TEXT,
 FOREIGN KEY(doc_id) REFERENCES docs(id));
CREATE TABLE IF NOT EXISTS vectors (
 id INTEGER PRIMARY KEY, corpus_id TEXT, kind TEXT, embedding TEXT);
'''

def connect():
    conn = sqlite3.connect(DB_PATH); conn.row_factory = sqlite3.Row; return conn

def init_db(conn):
    conn.executescript(DDL); conn.commit()

def insert_doc(conn, d):
    cur = conn.execute('INSERT INTO docs(corpus_id,uri,title,media_type,bytes,created_at) VALUES(?,?,?,?,?,datetime("now"))',
        (d['corpus_id'], d['uri'], d.get('title'), d.get('media_type','text/plain'), d.get('bytes',0)))
    return cur.lastrowid

def insert_chunks(conn, doc_id, chunks):
    conn.executemany('INSERT INTO chunks(doc_id,ordinal,text) VALUES(?,?,?)', [(doc_id,i,t) for i,t in enumerate(chunks)])

def upsert_vector(conn, row_id, corpus_id, kind, emb):
    conn.execute('INSERT INTO vectors(id,corpus_id,kind,embedding) VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET corpus_id=excluded.corpus_id, kind=excluded.kind, embedding=excluded.embedding',
        (row_id, corpus_id, kind, json.dumps(emb)))
```

### `src/gqa/embeddings.py`
```python
from __future__ import annotations
import os
from typing import List
from openai import OpenAI

def client() -> OpenAI:
    return OpenAI(api_key=os.environ.get('OPENAI_API_KEY'))

def embed(texts: List[str], model: str | None = None) -> List[List[float]]:
    model = model or os.environ.get('MODEL_EMBEDDINGS','text-embedding-3-small')
    resp = client().embeddings.create(model=model, input=texts)
    return [d.embedding for d in resp.data]
```

### `src/gqa/vsearch.py` (FAISS or NumPy)
```python
from __future__ import annotations
import json, sqlite3, numpy as np
try:
    import faiss  # type: ignore
except Exception:
    faiss = None

def _v(s):
    return np.array(json.loads(s), dtype='float32')

def topk_for_query(conn: sqlite3.Connection, corpus_id: str, qvec, k=20):
    rows = conn.execute('SELECT id, embedding FROM vectors WHERE corpus_id=? AND kind=?', (corpus_id,'chunk')).fetchall()
    if not rows: return []
    if faiss:
        X = np.vstack([_v(r['embedding']) for r in rows]); faiss.normalize_L2(X)
        q = np.array([qvec], dtype='float32'); faiss.normalize_L2(q)
        index = faiss.IndexFlatIP(X.shape[1]); index.add(X)
        D,I = index.search(q, min(k,len(rows)))
        return [(rows[i]['id'], float(D[0][j])) for j,i in enumerate(I[0])]
    q = np.array(qvec, dtype='float32'); q /= (np.linalg.norm(q)+1e-9)
    scored = []
    for r in rows:
        v = _v(r['embedding']); v /= (np.linalg.norm(v)+1e-9)
        scored.append((r['id'], float(np.dot(q,v))))
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:k]
```

### `src/gqa/graph.py` (Neo4j loader/query)
```python
from __future__ import annotations
import os
from typing import Iterable
from neo4j import GraphDatabase

NEO4J_URI=os.getenv('NEO4J_URI','neo4j://localhost:7687')
NEO4J_USER=os.getenv('NEO4J_USER','neo4j')
NEO4J_PASSWORD=os.getenv('NEO4J_PASSWORD','password')

def driver():
    return GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

def upsert_triples(triples: Iterable[dict]):
    cypher='''
    UNWIND $rows AS row
    MERGE (s:Concept {id: row.s_id}) SET s.name=row.s, s.kind=coalesce(row.s_kind,'Concept')
    MERGE (o:Concept {id: row.o_id}) SET o.name=row.o, o.kind=coalesce(row.o_kind,'Concept')
    MERGE (s)-[r:REL {type: row.p}]->(o)
    ON CREATE SET r.confidence=coalesce(row.confidence,0.7)
    '''
    with driver().session() as sess:
        sess.run(cypher, rows=list(triples))

def neighborhood(concept: str, limit: int = 50):
    cypher='''
    MATCH (n:Concept) WHERE toLower(n.name)=toLower($name)
    CALL {
      WITH n MATCH (n)-[r:REL]->(m) RETURN n,r,m LIMIT $limit
    }
    RETURN n, r, m
    '''
    with driver().session() as sess:
        return list(sess.run(cypher, name=concept, limit=limit))
```

### `src/gqa/ingest.py` (TXT + URL → SQLite + Neo4j)
```python
from __future__ import annotations
import os, glob, httpx
from bs4 import BeautifulSoup
from gqa.db_sqlite import connect, init_db, insert_doc, insert_chunks, upsert_vector
from gqa.embeddings import embed
from gqa.graph import upsert_triples

CHUNK_SIZE = 700
CHUNK_OVERLAP = 120

def _split(text: str):
    text=text.strip()
    chunks=[]; i=0
    while i < len(text):
        chunks.append(text[i:i+CHUNK_SIZE])
        i += CHUNK_SIZE - CHUNK_OVERLAP
    return chunks

def _fetch_url(url: str) -> str:
    r = httpx.get(url, timeout=30.0, follow_redirects=True)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, 'html.parser')
    for tag in soup(['script','style','noscript']): tag.decompose()
    return soup.get_text(separator=' ', strip=True)

def ingest(corpus_id: str, txt_dir: str | None, urls: list[str] | None):
    conn = connect(); init_db(conn)
    # TXT files
    if txt_dir and os.path.isdir(txt_dir):
        for p in sorted(glob.glob(os.path.join(txt_dir,'**','*.txt'), recursive=True)):
            with open(p,'r',encoding='utf-8', errors='ignore') as fh:
                text = fh.read()
            chunks = _split(text)
            doc_id = insert_doc(conn, {'corpus_id': corpus_id, 'uri': p, 'title': os.path.basename(p), 'media_type':'text/plain', 'bytes': len(text.encode('utf-8'))})
            insert_chunks(conn, doc_id, chunks)
            vecs = embed(chunks)
            for i,_ in enumerate(chunks):
                upsert_vector(conn, row_id=doc_id*10_000 + i, corpus_id=corpus_id, kind='chunk', emb=vecs[i])
            conn.commit()
    # URLs
    for u in (urls or []):
        try:
            text = _fetch_url(u)
        except Exception:
            continue
        chunks = _split(text)
        doc_id = insert_doc(conn, {'corpus_id': corpus_id, 'uri': u, 'title': u, 'media_type':'text/html', 'bytes': len(text.encode('utf-8'))})
        insert_chunks(conn, doc_id, chunks)
        vecs = embed(chunks)
        for i,_ in enumerate(chunks):
            upsert_vector(conn, row_id=doc_id*10_000 + i, corpus_id=corpus_id, kind='chunk', emb=vecs[i])
        conn.commit()

    # OPTIONAL: simple LLM-based triple extraction (pseudo-call)
    # Here you'd iterate over chunk texts and call your LLM to emit triples.
    # Example stub rows for upsert:
    demo_triples = [
        {'s_id':'concept:auth','s':'authentication','p':'relates_to','o_id':'concept:oauth2','o':'OAuth 2.0','confidence':0.9},
    ]
    upsert_triples(demo_triples)

if __name__=='__main__':
    import sys
    corpus_id = sys.argv[1] if len(sys.argv)>1 else 'corpus1'
    txt_dir = sys.argv[2] if len(sys.argv)>2 else None
    urls = sys.argv[3:] if len(sys.argv)>3 else []
    ingest(corpus_id, txt_dir, urls)
```

### `app.py` (Streamlit — Q&A + Graph)
```python
import os, streamlit as st
from gqa.db_sqlite import connect, init_db
from gqa.embeddings import embed
from gqa.vsearch import topk_for_query
from gqa.graph import neighborhood

st.set_page_config(page_title='Graph QnA', layout='wide')
st.title('🕸️ Universal Knowledge‑Graph Builder')

conn = connect(); init_db(conn)
corpus_id = st.text_input('Corpus ID', 'corpus1')
question = st.text_input('Ask a question', 'How does authentication relate to OAuth?')
concept_hint = st.text_input('Concept focus (optional)', 'authentication')

if st.button('Search') and question:
    qvec = embed([question])[0]
    hits = topk_for_query(conn, corpus_id, qvec, k=15)
    st.subheader('Top chunks')
    for cid,score in hits:
        row = conn.execute('SELECT d.uri, c.text FROM chunks c JOIN docs d ON c.doc_id=d.id WHERE c.id=?', (cid % 10_000,)).fetchone()
        if not row: continue
        st.markdown(f'*{row["uri"]}* — score={score:.3f}')
        st.write(row['text'][:400] + ('…' if len(row['text'])>400 else ''))
    if concept_hint:
        st.subheader('Graph neighborhood')
        try:
            rows = neighborhood(concept_hint, limit=50)
            st.caption(f"Returned {len(rows)} edges around '{concept_hint}'.")
        except Exception as e:
            st.warning(f'Neo4j not reachable: {e}')
```

## Other Considerations (gotchas)
- **Replit**: Run Neo4j in **AuraDB Free** and connect via env vars; local Neo4j is fine on your machine.
- **100 MB cap**: enforce input size; skip overly large pages; limit chunk count.
- **HTML cleaning**: remove scripts/styles; respect robots if needed.
- **Dedup**: hash content to avoid duplicate pages/files.
- **Triples quality**: add canonicalization/alias mapping (lemmatize lower‑case names, collapse synonyms).
- **PII/secrets**: don’t index secrets; add denylist filters.
- **FAISS optional**: graceful fallback to NumPy ensures portability.

## Documentation to Reference
- SQLite (WAL/FTS5/pragmas)
- Neo4j + Cypher + Aura docs
- OpenAI embeddings & chat
- PyVis/Streamlit for graph viz
- BeautifulSoup/HTTPX for web ingest
