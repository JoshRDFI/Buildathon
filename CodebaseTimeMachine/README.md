# Codebase Time Machine (SQLite Edition)

Navigate any codebase through time, understand feature/architecture evolution, and answer "why" questions with commit-grounded evidence — using **SQLite3** plus **FAISS (optional) or NumPy** for vector search. Runs locally and on Replit.

## Features

- **Repo ingest & mining** via PyDriller; full DAG walk, rename detection
- **Semantic timeline**: commit/roll-up summaries; vectors stored in SQLite
- **Why/How Q&A** with evidence-linked commits
- **Visuals**: ownership, complexity (Lizard), churn/coupling, release map
- **Link commits** to issues/PRs (optional GitHub/Jira tokens)

## Quick Start

### 1. Prerequisites
- Python 3.12+
- git CLI
- uv (`pip install uv`)
- (Optional) `faiss-cpu` for faster vector search (NumPy fallback included)

**Note:** This project uses `uv` for dependency management. `pip` should not be used directly.

### 2. Setup
```bash
# Clone and setup
git clone <your-repo>
cd CodebaseTimeMachine

# Option A: Quick setup with install script
python install.py

# Option B: Manual setup
# Create virtual environment and install dependencies
uv venv
uv pip install -e .

# Optional: Install FAISS for faster vector search
uv pip install faiss-cpu

# Alternative: Using uv with requirements.txt
uv pip install -r requirements.txt
```

**Important:** Always use `uv` for dependency management. Do not use `pip` directly.

### 3. Environment Configuration
Create a `.env` file:
```bash
OPENAI_API_KEY=sk-...replace-me...
MODEL_EMBEDDINGS=text-embedding-3-small
MODEL_CHAT=gpt-4o-mini
DB_PATH=ctm.db
```

### 4. Index a Repository
```bash
# Load environment variables
set -a; source .env; set +a

# Index a repository
uv run python index_repo.py https://github.com/psf/requests.git requests
```

### 5. Launch the UI
```bash
uv run streamlit run app.py
```

**Note:** All commands should be run with `uv run` to ensure the correct environment is used.

## Usage

1. **Open the Streamlit app** in your browser
2. **Enter a Repo ID** (e.g., "requests" for the indexed repository)
3. **Ask questions** like:
   - "How did authentication evolve?"
   - "When was the API redesigned?"
   - "What caused the performance regression?"
4. **Explore commits** with semantic search results
5. **View file changes** and statistics for each commit

## Architecture

- **Indexer** → mine git, compute complexity, embed commit text, persist to SQLite
- **Retriever** → hybrid search (keyword+vector), filters
- **Reasoner** → structured prompts with citations (commit hash/date/file)
- **Frontend (Streamlit)** → timeline, charts, commit viewer

## Tech Stack

- Python 3.12 + uv
- SQLite3 file DB (`ctm.db`)
- Vector search: FAISS (`faiss-cpu`) if available; fallback NumPy cosine
- PyDriller, Lizard, Streamlit, OpenAI embeddings (`text-embedding-3-small`)

## Database Schema

The SQLite database contains:
- `repos` - Repository metadata
- `commits` - Commit information and statistics
- `commit_files` - File changes per commit
- `summaries` - Generated summaries at different levels
- `vectors` - Embeddings for semantic search

## Development

### Project Structure
```
CodebaseTimeMachine/
├─ app.py                 # Streamlit frontend
├─ src/
│  ├─ __init__.py        # Package initialization
│  ├─ db.py             # Database operations
│  ├─ embeddings.py     # OpenAI embeddings
│  ├─ vsearch.py        # Vector search (FAISS/NumPy)
│  └─ index_repo.py     # Repository indexing
├─ pyproject.toml        # Dependencies and metadata
├─ requirements.txt      # Dependencies for uv
├─ test_setup.py        # Setup verification script
├─ index_repo.py        # Standalone indexing script
└─ README.md            # This file
```

### Adding Features

1. **New visualizations**: Extend `app.py` with Plotly charts
2. **Additional metrics**: Use Lizard for complexity analysis
3. **Issue linking**: Integrate GitHub/Jira APIs
4. **Advanced search**: Add filters for authors, date ranges, file types

## Troubleshooting

### Common Issues

1. **OpenAI API Key**: Ensure your API key is set in `.env`
2. **FAISS Installation**: If FAISS fails to install, the NumPy fallback will be used automatically
3. **Large Repositories**: Indexing large repos may take time; consider using smaller test repos first
4. **Memory Usage**: Vector operations can be memory-intensive; monitor system resources

### Replit Deployment

- Add secrets for `OPENAI_API_KEY`, etc.
- `ctm.db` is persisted in the repo workspace
- If `faiss-cpu` cannot be installed, the NumPy fallback is used automatically

## License

MIT License - see LICENSE file for details.
