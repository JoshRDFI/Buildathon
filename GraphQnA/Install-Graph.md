# Universal Knowledge‑Graph Builder — Install.md (GraphQnA)

This project uses **SQLite3** for documents/embeddings and **Neo4j** for the knowledge graph. Vector search uses **FAISS (optional)** with **NumPy fallback**. Works locally and on **Replit**.

## 1) Prereqs
- Python 3.12+
- git CLI
- uv (`pip install uv`)
- SQLite (bundled with Python)
- **Neo4j**: Local server **or** Neo4j **AuraDB Free** (recommended for Replit)

## 2) Directory
`GraphQnA/` (separate from other projects)

## 3) `.env` template
```
OPENAI_API_KEY=sk-...replace-me...
MODEL_EMBEDDINGS=text-embedding-3-small
MODEL_CHAT=gpt-4o-mini
DB_PATH=gqa.db
# Neo4j (use Aura for Replit)
NEO4J_URI=neo4j+s://<your-aura-id>.databases.neo4j.io
NEO4J_USER=neo4j
NEO4J_PASSWORD=your-secret
```

## 4) `pyproject.toml`
```toml
[project]
name = "graph-qna"
version = "0.1.0"
description = "Convert a document archive into an interactive knowledge graph with NL Q&A (SQLite + Neo4j)."
readme = "README.md"
requires-python = ">=3.12"
dependencies = [
  "openai>=1.0.0",
  "httpx>=0.27",
  "beautifulsoup4>=4.12",
  "streamlit>=1.35",
  "pyvis>=0.3.2",
  "plotly>=5.20",
  "neo4j>=5.20",
  "numpy>=1.26",
  "python-dotenv>=1.0"
  # Optional ANN acceleration:
  # "faiss-cpu>=1.8.0; platform_system != 'Windows'",
]

[project.scripts]
# optional entrypoints later

[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"
```

## 5) Bootstrap with uv
```bash
uv sync
# Optional ANN acceleration (Linux/macOS):
uv add faiss-cpu
```

## 6) Create source files
Create the following files using the examples in **INITIAL.md**:
```
src/__init__.py
src/db_sqlite.py
src/embeddings.py
src/vsearch.py
src/graph.py
src/ingest.py
src/llm.py
src/utils.py
app.py
```
And `src/__init__.py` should contain:
```python
__version__ = "0.1.0"
__author__ = "GraphQnA Team"
```

## 7) Ingest data
```bash
# Load environment variables
source .env

# Ingest TXT directory only
uv run python -c "
import sys
sys.path.insert(0, 'src')
from ingest import ingest
result = ingest('corpus1', txt_dir='./data/txt')
print(f'Processed: {result}')
"

# Ingest URLs
uv run python -c "
import sys
sys.path.insert(0, 'src')
from ingest import ingest
result = ingest('corpus1', urls=['https://example.com/article1', 'https://example.com/article2'])
print(f'Processed: {result}')
"
```

## 8) Run the UI
```bash
uv run streamlit run app.py
```
Open the URL and query your corpus; add a **Concept focus** to see its Neo4j neighborhood.

## 9) Neo4j notes
- **Local**: start Neo4j Desktop/Server; set `NEO4J_URI=neo4j://localhost:7687`.
- **AuraDB (Replit)**: use the `neo4j+s://...` URI and copy creds into Replit Secrets.
- The sample `upsert_triples` writes `:Concept` nodes and `:REL` edges; customize as needed.

## 10) Testing
```bash
uv run python test_setup.py
uv run python test_git_integration.py
```

## 11) Next Steps
- Add LLM function for high‑precision triple extraction per chunk
- Canonicalize concept labels (lower‑case, lemmatize, alias map)
- Graph viz with PyVis driven from Cypher query results
- NL2Cypher for concept‑centric graph questions
