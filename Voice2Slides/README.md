# Voice to Slide Deck 🎙️ → 📑

Transform your voice into polished slide decks with AI. Upload or record audio, get it transcribed, and automatically generate beautiful slide presentations with speaker notes.

## ✨ Features

- **🎤 Audio Input**: Upload audio files (WAV, MP3, M4A, WEBM)
- **🎯 AI Transcription**: Powered by OpenAI's GPT-4o Transcribe for accurate speech-to-text
- **🤖 Smart Deck Generation**: AI creates structured slide decks with 5+ slides, bullet points, and speaker notes
- **🎨 Beautiful Rendering**: Generate Reveal.js HTML presentations with multiple themes
- **📄 PDF Export**: Export slides to PDF using headless Chromium
- **💾 Persistent Storage**: Save decks to local SQLite database with ChromaDB vector embeddings for future retrieval
- **🔍 Vector Search**: Find similar slides and content across your presentations
- **📝 Speaker Notes**: Download detailed speaker notes for each slide

## 🚀 Quick Start

### Prerequisites

- Python 3.12+
- OpenAI API key
- FFmpeg (for audio processing)

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd Voice2Slides
   ```

2. **Install dependencies using uv**
   ```bash
   # Install uv if you haven't already
   curl -LsSf https://astral.sh/uv/install.sh | sh
   
   # Install project dependencies
   uv sync
   
   # Install Playwright browser for PDF export
   uv run playwright install chromium
   ```

3. **Set up environment variables**
   ```bash
   cp env.example .env
   # Edit .env with your API keys
   ```

4. **Install FFmpeg** (for audio processing)
   ```bash
   # Ubuntu/Debian
   sudo apt-get update && sudo apt-get install -y ffmpeg
   
   # macOS
   brew install ffmpeg
   
   # Windows
   # Download from https://ffmpeg.org/download.html
   ```

5. **Run the application**
   ```bash
   uv run streamlit run app.py
   ```

## 🔧 Configuration

### Environment Variables

Create a `.env` file with the following variables:

```env
# Required
OPENAI_API_KEY=sk-your-openai-api-key

# Model Configuration (optional)
OPENAI_TRANSCRIBE_MODEL=gpt-4o-transcribe  # or whisper-1
OPENAI_CHAT_MODEL=gpt-4o-mini              # or o4-mini
OPENAI_EMBEDDINGS_MODEL=text-embedding-3-small

# Local database files will be created automatically:
# - voice2slides.db (SQLite)
# - chroma_db/ (ChromaDB vector storage)
```

### Local Database Setup

The application automatically creates:
- **SQLite database** (`voice2slides.db`) for deck metadata and content
- **ChromaDB** (`chroma_db/` directory) for vector embeddings and similarity search

No additional setup required - databases are created automatically on first use.

## 📖 Usage

1. **Upload Audio**: Go to the "Audio Input" tab and upload an audio file
2. **Review Transcript**: Edit the generated transcript if needed
3. **Generate Deck**: Let AI create your slide deck with bullet points and speaker notes
4. **Preview & Export**: View your slides and export as PDF, HTML, or save to database

## 🏗️ Architecture

```
Voice2Slides/
├── app.py                 # Main Streamlit application
├── src/voice2slides/      # Core modules
│   ├── audio.py          # Audio processing & transcription
│   ├── llm.py            # AI deck generation
│   ├── render.py         # HTML/PDF rendering
│   ├── storage.py        # MongoDB integration
│   └── schemas.py        # Pydantic data models
├── templates/            # Jinja2 templates
│   └── reveal.html.j2    # Reveal.js HTML template
├── artifacts/            # Generated outputs (gitignored)
└── scripts/              # Utility scripts
```

## 🛠️ Development

### Project Structure

- **`src/voice2slides/`**: Core application modules
- **`templates/`**: Jinja2 templates for HTML generation
- **`artifacts/`**: Generated HTML and PDF files
- **`scripts/`**: Utility scripts and configurations

### Key Components

- **Audio Processing**: Uses `pydub` and FFmpeg for audio normalization
- **AI Integration**: OpenAI API for transcription, deck generation, and embeddings
- **Rendering**: Jinja2 templates + Reveal.js for beautiful presentations
- **PDF Export**: Playwright/Chromium for high-quality PDF generation
- **Storage**: SQLite + ChromaDB for local vector search capabilities

## 🚀 Deployment

### Local Development
```bash
uv run streamlit run app.py
```

### Replit Deployment
1. Fork this repository to Replit
2. Add environment variables in Replit Secrets
3. Run the application

### Docker Deployment
```bash
# Build image
docker build -t voice2slides .

# Run container
docker run -p 8501:8501 -e OPENAI_API_KEY=your-key voice2slides
```

## 🔍 Troubleshooting

### Common Issues

1. **Playwright fails**: Ensure Chromium is installed
   ```bash
   uv run playwright install chromium
   ```

2. **Audio processing errors**: Verify FFmpeg is installed and accessible

3. **MongoDB connection**: Check your connection string and network access

4. **OpenAI API errors**: Verify your API key and rate limits

### Debug Mode
```bash
uv run streamlit run app.py --logger.level=debug
```

## 📊 API Reference

### Core Functions

- `transcribe_audio(file_bytes, model)`: Transcribe audio to text
- `plan_deck(transcript, model)`: Generate slide deck from transcript
- `render_deck_html(deck, theme)`: Render deck to HTML
- `export_pdf_from_html(html_path)`: Export HTML to PDF

### Data Models

- `Deck`: Main deck structure with topic and slides
- `Slide`: Individual slide with title, bullets, and notes

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- OpenAI for transcription and AI capabilities
- MongoDB Atlas for vector search
- Reveal.js for beautiful presentations
- Streamlit for the web interface
- Playwright for PDF generation

---

**Voice to Slide Deck** - Transform voice to slides with AI 🎙️ → 📑
