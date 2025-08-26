# Visual Memory Search

A production-ready visual memory search system that indexes screenshots with OCR, AI vision, and vector embeddings to enable natural language search across visual content.

## Features

- **Smart Indexing Pipeline**: OCR text extraction, AI-powered captioning and tagging, perceptual hash deduplication
- **Hybrid Search Engine**: Vector similarity search on text and image embeddings combined with BM25 keyword search
- **Streamlit Web Interface**: Natural language queries with ranked results and explanations
- **Production Ready**: MongoDB Atlas storage, structured logging, caching, error handling

## Quick Start

### 1. **Install UV Package Manager**:
```bash
# Install UV if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. **Clone and Setup Project**:
```bash
git clone <repository-url>
cd VisualMemorySearch

# Create virtual environment and install dependencies
uv venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
uv sync
```

### 3. **Install System Dependencies**:
```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install tesseract-ocr tesseract-ocr-eng

# macOS  
brew install tesseract
```

### 4. **Configure Environment**:
```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your API key
# Required: OPENAI_API_KEY
```

### 5. **Setup SQLite Database**:
```bash
# Initialize database (automatic - happens on first run)
uv run python scripts/setup_sqlite.py

# Optional: Validate database setup
uv run python scripts/setup_sqlite.py --validate

# Optional: View database information
uv run python scripts/setup_sqlite.py --info
```

### 6. **Index Your Screenshots**:
```bash
# Index screenshots from a directory
uv run python scripts/index_folder.py ~/Screenshots --recursive

# Or index the included sample screenshots
uv run python scripts/index_folder.py screenshots/ --recursive
```

### 7. **Run Search Interface**:
```bash
# Start Streamlit web interface
uv run streamlit run streamlit_app.py

# Open http://localhost:8501 in your browser
```

## Requirements

- Python 3.12+
- OpenAI API key
- Tesseract OCR (system dependency)
- SQLite 3.38+ (usually included with Python)

## System Dependencies

```bash
# Ubuntu/Debian
sudo apt-get install tesseract-ocr tesseract-ocr-eng

# macOS
brew install tesseract
```

## Configuration

Set these environment variables in your `.env` file:

- `OPENAI_API_KEY`: Your OpenAI API key
- `DATABASE_PATH`: SQLite database path (default: data/visual_memory.db)
- `SCREENSHOTS_TABLE`: Screenshots table name (default: screenshots)
- `VECTORS_TABLE`: Vector embeddings table prefix (default: vectors)

## Architecture

The system consists of several key components:

- **Indexing Pipeline**: OCR processing, AI vision analysis, embedding generation
- **Database Layer**: SQLite with sqlite-vss for vector search and FTS5 for text search
- **Search Engine**: Hybrid search combining vector similarity and full-text search
- **Web Interface**: Streamlit app for natural language queries

## Usage Examples

```python
# Index a single screenshot
from src.indexing import index_screenshot
result = index_screenshot("path/to/screenshot.png")

# Search for screenshots
from src.search import hybrid_search
results = hybrid_search("error message about authentication")

# Get top 5 results with explanations
for result in results[:5]:
    print(f"Score: {result.final_score:.3f} - {result.explanation}")
```

## Development

```bash
# Run linting and formatting
uv run ruff check src/ --fix
uv run ruff format src/

# Run type checking
uv run mypy src/

# Run tests
uv run pytest tests/ -v
```

## Troubleshooting

### Common Setup Issues

**Virtual Environment Not Activated**:
```bash
# Make sure you're in the UV virtual environment
source .venv/bin/activate  # Linux/Mac
# or
.venv\Scripts\activate     # Windows
```

**Missing .env File**:
```bash
# Copy the example and edit with your credentials
cp .env.example .env
# Then edit .env with your OPENAI_API_KEY and MONGODB_URI
```

**Tesseract Not Found**:
```bash
# Ubuntu/Debian
sudo apt-get install tesseract-ocr tesseract-ocr-eng

# macOS
brew install tesseract

# Verify installation
tesseract --version
```

**SQLite Database Issues**:
- Check that the data directory has write permissions
- Verify SQLite version: `sqlite3 --version` (requires 3.38+)
- Run database validation: `uv run python scripts/setup_sqlite.py --validate`
- Check database info: `uv run python scripts/setup_sqlite.py --info`

**Vector Search Errors**:
- Ensure sqlite-vss extension is properly loaded
- Check vector dimensions match expected sizes:
  - Text vectors: 1536 dimensions (OpenAI text-embedding-3-small)
  - Image vectors: 1024 dimensions (OpenCLIP ViT-L/14)
- Restart application to reload database schema

**OpenAI API Issues**:
- Verify your API key has sufficient credits
- Check rate limits if getting 429 errors
- Enable caching to reduce API costs: `ENABLE_CACHING=true` in .env

### Performance Optimization

**For Large Screenshot Collections**:
```bash
# Use batch processing
uv run python scripts/index_folder.py ~/Screenshots --batch-size 50 --recursive

# Monitor progress
uv run python scripts/index_folder.py ~/Screenshots --verbose --recursive
```

**GPU Acceleration** (Optional):
```bash
# Install CUDA-enabled PyTorch for faster image embedding
uv pip install --index-url https://download.pytorch.org/whl/cu124 torch torchvision
```

## License

MIT License - see LICENSE file for details.