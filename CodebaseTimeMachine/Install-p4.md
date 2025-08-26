# Codebase Time Machine — Install.md (SQLite Edition)

This setup uses **SQLite3** for storage and **FAISS (optional) / NumPy** for vector search so it runs locally and on Replit.

## 1) Prerequisites
- Python 3.12+
- git CLI
- uv (`pip install uv`)
- (Optional) `faiss-cpu` for faster vector search (NumPy fallback included)

## 2) Project layout
```
CodebaseTimeMachine/
├─ app.py
├─ src/
│  └─ ctm/
│     ├─ __init__.py
│     ├─ db.py
│     ├─ embeddings.py
│     ├─ vsearch.py
│     └─ index_repo.py
├─ pyproject.toml
├─ .env
└─ README.md
```

## 3) Create `.env`
```
OPENAI_API_KEY=sk-...replace-me...
MODEL_EMBEDDINGS=text-embedding-3-small
MODEL_CHAT=gpt-4o-mini
DB_PATH=ctm.db
```
Optional:
```
GITHUB_TOKEN=ghp_...optional...
JIRA_BASE_URL=https://your-domain.atlassian.net
JIRA_TOKEN=...optional...
```

## 4) `pyproject.toml`
```toml
[project]
name = "codebase-time-machine"
version = "0.2.0"
description = "Navigate any codebase through time with semantic timelines and visual analytics (SQLite + FAISS/NumPy)."
readme = "README.md"
requires-python = ">=3.12"
dependencies = [
  "openai>=1.0.0",
  "pydriller>=2.7",
  "gitpython>=3.1",
  "python-dotenv>=1.0",
  "streamlit>=1.35",
  "plotly>=5.20",
  "pyvis>=0.3.2",
  "rich>=13.7",
  "tenacity>=8.2",
  "lizard>=1.17",
  "numpy>=1.26"
  # Optional acceleration on Linux/macOS:
  # "faiss-cpu>=1.8.0; platform_system != 'Windows'",
]

[project.scripts]
ctm-index = "ctm.index_repo:index_repo"

[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"
```

## 5) Bootstrap (uv)
```bash
uv venv
uv pip install -e .
# Optional ANN acceleration:
uv pip install faiss-cpu
```

## 6) Seed source files
Create `src/ctm/__init__.py` with `__all__ = []` and copy the rest from **INITIAL.md** example code.

## 7) DB init
`init_db()` runs automatically; SQLite file path is `DB_PATH` (default `ctm.db`). WAL mode is enabled.

## 8) Index a repo
```bash
. .venv/bin/activate
set -a; source .env; set +a
uv run python -m ctm.index_repo https://github.com/psf/requests.git requests
```

## 9) Launch the UI
```bash
uv run streamlit run app.py
```

## 10) Replit notes
- Add secrets for `OPENAI_API_KEY`, etc.
- `ctm.db` is persisted in the repo workspace.
- If `faiss-cpu` cannot be installed, the NumPy fallback is used automatically.

## 11) Testing
```bash
uv pip install pytest
uv run pytest -q
```
