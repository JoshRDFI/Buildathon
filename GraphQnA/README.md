# Universal Knowledge-Graph Builder (GraphQnA)

A powerful tool to convert document archives (TXT files and URLs) into interactive knowledge graphs with natural-language Q&A capabilities.

## Features

- **Document Ingestion**: Process TXT files and web pages from URLs
- **Intelligent Chunking**: Split documents into semantic chunks with overlap
- **Vector Embeddings**: Store document embeddings in SQLite with FAISS/NumPy search
- **Knowledge Graph**: Extract concepts and relationships using LLM, store in Neo4j
- **Interactive Visualization**: Browse and explore the knowledge graph
- **Natural Language Q&A**: Ask questions and get answers with citations

## Architecture

- **SQLite3**: Document storage, chunks, and vector embeddings
- **Neo4j**: Knowledge graph storage (concepts and relationships)
- **OpenAI**: Embeddings and LLM-powered concept extraction
- **Streamlit**: Web interface for interaction
- **FAISS/NumPy**: Vector similarity search

## Quick Start

1. **Install dependencies**:
   ```bash
   uv sync
   ```

2. **Set up environment variables**:
   ```bash
   cp env.example .env
   # Edit .env with your API keys and Neo4j credentials
   ```

3. **Test the setup**:
   ```bash
   uv run python test_setup.py
   ```

4. **Run the application**:
   ```bash
   uv run streamlit run app.py
   ```

5. **Verify import structure**:
   ```bash
   uv run python demo.py
   ```

## Prerequisites

- **Python 3.12+**
- **OpenAI API Key** (required for embeddings and LLM features)
- **Neo4j Database** (optional, for graph features)
  - Local Neo4j instance, or
  - Neo4j AuraDB (cloud service)

## Installation

### Using uv (Recommended)
```bash
# Install uv if you haven't already
curl -LsSf https://astral.sh/uv/install.sh | sh

# Clone and setup
git clone <repository-url>
cd GraphQnA
uv sync
```

### Alternative: Using pip
```bash
pip install -r requirements.txt
```

## Environment Variables

Create a `.env` file with the following variables:

```env
OPENAI_API_KEY=your_openai_api_key
NEO4J_URI=neo4j://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password
DB_PATH=gqa.db
MODEL_EMBEDDINGS=text-embedding-3-small
```

## Usage

### 1. Document Ingestion
- **Git Repositories**: Clone and process entire repositories with configurable file types
- **Text Files**: Add TXT files to a directory and specify the path
- **URLs**: Provide a list of URLs to fetch and process
- **Processing**: Documents are automatically chunked, embedded, and analyzed

### 2. Knowledge Graph Building
- **Concept Extraction**: LLM automatically extracts concepts and relationships
- **Graph Storage**: Triples are stored in Neo4j for graph operations
- **Visualization**: Explore the graph structure and relationships

### 3. Search and Q&A
- **Vector Search**: Find relevant document chunks using semantic similarity
- **Graph Search**: Explore concept neighborhoods and relationships
- **Natural Language Q&A**: Ask questions and get answers with citations

### 4. Example Workflow
```bash
# 1. Start the application
uv run streamlit run app.py

# 2. In the Ingest tab, you can:
#    - Process sample data: Enter "sample_data" as the text directory path
#    - Clone a Git repository: Enter repository URL and select file types
#    - Process URLs: Add web page URLs to fetch and analyze

# 3. In the Search tab, try queries like:
# - "authentication methods"
# - "OAuth 2.0 security"

# 4. In the Graph tab, explore concepts like:
# - "authentication"
# - "OAuth"

# 5. In the Q&A tab, ask questions like:
# - "How does OAuth 2.0 work?"
# - "What are the security best practices for APIs?"
```

## Project Structure

```
src/
├── __init__.py
├── db_sqlite.py      # SQLite database operations
├── embeddings.py     # OpenAI embeddings
├── vsearch.py        # Vector search (FAISS/NumPy)
├── graph.py          # Neo4j graph operations
├── ingest.py         # Document ingestion pipeline
├── llm.py            # LLM operations for extraction
└── utils.py          # Utility functions
app.py                # Streamlit web interface
requirements.txt      # Dependencies
```

## Development

### Code Quality
- **Code formatting**: `uv run black src/`
- **Import sorting**: `uv run isort src/`
- **Type checking**: `uv run mypy src/`
- **Testing**: `uv run pytest`

### Testing
```bash
# Run the setup test
uv run python test_setup.py

# Test Git integration
uv run python test_git_integration.py

# Run with sample data
uv run python -c "
import sys
sys.path.insert(0, 'src')
from ingest import ingest
result = ingest('test', txt_dir='sample_data')
print(f'Processed: {result}')
"
```

### Troubleshooting

#### Common Issues
1. **OpenAI API Key not set**
   - Ensure `OPENAI_API_KEY` is set in your `.env` file
   - Verify the API key is valid and has sufficient credits

2. **Neo4j connection failed**
   - Check if Neo4j is running (local) or accessible (cloud)
   - Verify connection details in `.env` file
   - Graph features will be disabled if Neo4j is unavailable

3. **Import errors**
   - Ensure all dependencies are installed: `uv sync`
   - Check Python version (requires 3.12+)
   - Activate the uv environment: `uv shell`

4. **Git repository cloning failed**
   - Ensure Git is installed and accessible: `git --version`
   - Check repository URL and branch name
   - Verify network connectivity for public repositories
   - For private repositories, ensure proper authentication

5. **Memory issues with large documents**
   - Reduce chunk size in `src/ingest.py`
   - Process documents in smaller batches
   - Consider using FAISS for better vector search performance

#### Performance Tips
- Use FAISS for faster vector search (install with `uv add faiss-cpu`)
- Process documents in batches for large corpora
- Use appropriate chunk sizes for your document types
- Monitor memory usage during ingestion

## License

MIT License
