# Employee Engagement Pulse 📊

A Slack-based employee engagement monitoring system with sentiment analysis and burnout prediction. This demo version uses synthetic data to demonstrate the full functionality.

## ✨ Features

- **📱 Synthetic Slack Data**: 4 team members, 40 messages with realistic sentiment patterns
- **🧠 Multi-Modal Sentiment Analysis**: Combines emoji reactions with OpenAI text analysis
- **📊 Interactive Dashboard**: Real-time sentiment trends and team insights
- **⚠️ Burnout Detection**: Early warning system with configurable thresholds
- **💾 Local MongoDB Storage**: Persistent data storage and aggregation
- **🔌 Slack-Ready**: Commented Slack integration code ready to enable

## 🚀 Quick Start

### Prerequisites

- Python 3.12+
- MongoDB (running locally)
- OpenAI API key

### 1. Setup Environment

```bash
# Install uv if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv sync

# Copy environment template
cp .env.example .env
# Edit .env with your OpenAI API key
```

### 2. Start MongoDB Locally

```bash
# macOS (with Homebrew)
brew services start mongodb-community

# Ubuntu/Debian
sudo systemctl start mongod

# Or run directly
mongod
```

### 3. Initialize Demo Data

```bash
# Setup synthetic data and sentiment analysis
uv run python scripts/setup_demo.py
```

### 4. Launch Dashboard

```bash
# Start Streamlit dashboard
uv run streamlit run app.py
```

Visit [http://localhost:8501](http://localhost:8501) to view the dashboard.

## 📊 Demo Data

The system generates exactly **40 synthetic messages** from 4 team personas:

- **Alex Chen** - Optimistic Team Lead (positive sentiment bias)
- **Morgan Rodriguez** - Stressed Developer (negative sentiment bias)  
- **Jordan Kim** - Neutral Contributor (balanced sentiment)
- **Casey Johnson** - Enthusiastic Junior (positive sentiment bias)

Messages are distributed across realistic Slack channels (#engineering, #general, #standup, etc.) with timestamp patterns spanning a week.

## 🏗️ Architecture

```
EmpEngagementPulse/
├── app.py                    # Streamlit dashboard
├── src/pulse/
│   ├── settings.py          # Configuration management
│   ├── database.py          # Local MongoDB operations
│   ├── synthetic_data.py    # Demo data generator (4×10 messages)
│   ├── sentiment.py         # Multi-modal sentiment analysis
│   ├── aggregator.py        # Daily/weekly rollups & burnout detection
│   └── slack_connector.py   # Slack integration (commented out)
├── scripts/
│   └── setup_demo.py       # Demo initialization script
└── pyproject.toml          # Dependencies & configuration
```

## 💡 Key Components

### Sentiment Analysis Pipeline

- **Emoji Scoring**: Configurable sentiment lexicon for emoji reactions
- **OpenAI Text Analysis**: GPT-4o-mini for workplace-context sentiment classification
- **Combined Scoring**: Weighted combination (60% text, 40% emoji)

### Aggregation System

- **Daily Rollups**: Per-channel sentiment averages, participation metrics
- **Weekly Trends**: Sentiment direction, burnout risk assessment
- **Burnout Detection**: Multi-factor analysis with actionable recommendations

### Dashboard Views

- **Overview**: Overall team sentiment and message distribution
- **Timeline**: Sentiment trends over time with user/channel breakdowns  
- **Team Analysis**: Individual team member sentiment patterns
- **Channel Analysis**: Channel-specific engagement metrics
- **Recent Messages**: Live message feed with sentiment scores

## 🔧 Configuration

### Environment Variables (.env)

```env
# MongoDB Local Connection
MONGODB_URI=mongodb://localhost:27017
MONGO_DB=pulse

# OpenAI API (REQUIRED)
OPENAI_API_KEY=sk-your-openai-api-key-here

# Demo Configuration  
DEMO_MODE=true
SYNTHETIC_DATA_COUNT=40
```

### Enabling Real Slack Integration

1. Set `DEMO_MODE=false` in `.env`
2. Add Slack API tokens to `.env`:
   ```env
   SLACK_BOT_TOKEN=xoxb-your-bot-token
   SLACK_APP_TOKEN=xapp-your-app-token
   ALLOWED_CHANNELS=C01234567,C08976543
   ```
3. Uncomment Slack SDK imports in `src/pulse/slack_connector.py`
4. Uncomment Slack integration code in the same file

## 🎯 Usage Examples

### Demo Mode (Current)

```bash
# Initialize with synthetic data
uv run python scripts/setup_demo.py

# Launch dashboard
uv run streamlit run app.py

# Regenerate data (via dashboard sidebar)
```

### Production Mode (When Ready)

```bash
# Set DEMO_MODE=false in .env
# Configure Slack tokens
# Uncomment Slack integration code

# Start Slack connector (background)
uv run python src/pulse/slack_connector.py

# Start dashboard (separate terminal)
uv run streamlit run app.py
```

## 📈 Burnout Detection

The system monitors multiple signals for early burnout warning:

- **Sentiment Thresholds**: Sustained negative sentiment below -0.3
- **Stress Keywords**: Detection of "blocked", "overwhelmed", "frustrated", etc.
- **Trend Analysis**: Declining sentiment patterns over multiple days
- **Participation Drops**: Reduced engagement relative to baseline

Recommendations are automatically generated based on detected risk factors.

## 🛠️ Development

### Code Quality

```bash
# Format code
uv run black src/

# Lint code  
uv run ruff check src/ --fix

# Type checking
uv run mypy src/
```

### Testing

```bash
# Run tests
uv run pytest

# Test database connection
uv run python -c "from src.pulse.database import db; print('✅' if db.connect() else '❌')"

# Validate synthetic data
uv run python -c "from src.pulse.synthetic_data import synthetic_generator; print(len(synthetic_generator.generate_messages()))"
```

## 🚨 Troubleshooting

### MongoDB Connection Issues

```bash
# Check if MongoDB is running
pgrep mongod

# Start MongoDB
# macOS: brew services start mongodb-community
# Linux: sudo systemctl start mongod

# Verify connection
mongo --eval "db.runCommand('ping')"
```

### OpenAI API Issues

- Ensure API key is valid and has sufficient credits
- Check `.env` file has correct `OPENAI_API_KEY`
- Verify model names are correctly specified

### Empty Dashboard

- Run `uv run python scripts/setup_demo.py` to initialize data
- Check MongoDB connection status in dashboard sidebar
- Use "🔄 Regenerate Demo Data" button in dashboard

## 📄 License

MIT License - Built for the Buildathon project demonstration.

## 🎯 Next Steps

This demo proves the core concept with minimal data. For production deployment:

1. **Scale Data Processing**: Handle thousands of messages per day
2. **Enhanced Analytics**: Topic modeling, team network analysis  
3. **Manager Alerts**: Proactive notifications for burnout risks
4. **Privacy Controls**: Message anonymization and retention policies
5. **Multi-Workspace**: Support multiple Slack workspaces

---

**Employee Engagement Pulse** - Transform team communication insights into actionable engagement strategies 📊✨