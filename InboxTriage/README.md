# Inbox Triage Assistant 📧

An intelligent email clustering and triage system that automatically groups emails into actionable clusters with one-click archive functionality. This demo version uses synthetic data to demonstrate the full clustering capabilities.

## ✨ Features

- **📧 200 Synthetic Emails**: Realistic email dataset with 6 categories
- **🤖 Smart Clustering**: ML-powered grouping using TF-IDF and K-means
- **📁 Descriptive Clusters**: Automatically named clusters (Newsletters, Work, Shopping, etc.)
- **⚡ One-Click Archive**: Archive individual emails or entire clusters
- **📊 Interactive Dashboard**: Real-time cluster visualization and management
- **🔗 Gmail-Ready**: Commented Gmail API integration code ready to enable

## 🚀 Quick Start

### Prerequisites

- Python 3.12+
- No external dependencies required for demo mode

### 1. Setup Environment

```bash
# Install uv if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv sync

# Use default .env (demo mode enabled)
```

### 2. Launch Application

```bash
# Start Streamlit dashboard
uv run streamlit run app.py
```

Visit [http://localhost:8501](http://localhost:8501) to use the application.

## 📊 Demo Data

The system generates **200 synthetic emails** across 6 realistic categories:

- **📰 Newsletters** (25%): Tech digests, weekly updates
- **💼 Work Updates** (20%): Team meetings, project status
- **👥 Social Media** (15%): LinkedIn, Twitter notifications  
- **🛒 Shopping** (15%): Amazon deals, order confirmations
- **💳 Financial** (10%): Bank statements, transaction alerts
- **👋 Personal** (15%): Friends, family communications

Each email includes realistic metadata: sender, timestamp, priority, read status.

## 🤖 Clustering Algorithm

### Smart Email Grouping

**Feature Extraction:**
- TF-IDF vectorization of subject + body + sender domain
- Text preprocessing with stemming and stopword removal
- N-gram analysis (1-2 grams) for better context

**Clustering Process:**
- Automatic optimal cluster detection (3-8 clusters)
- K-means clustering with cosine similarity
- Pattern-based cluster naming using predefined templates

**Cluster Naming:**
- Pattern recognition for common email types
- Keyword analysis from subjects and content
- Sender domain analysis for categorization
- Fallback to content-based naming

## 🏗️ Architecture

```
InboxTriage/
├── app.py                           # Streamlit dashboard
├── src/inbox_triage/
│   ├── settings.py                  # Configuration management
│   ├── synthetic_emails.py          # Demo data generator (200 emails)
│   └── clustering.py                # ML clustering algorithm
├── pyproject.toml                   # Dependencies & configuration
└── README.md                        # This file
```

## 💡 Dashboard Views

### 📊 Overview
- Total email and cluster metrics
- Cluster size distribution chart
- Original category breakdown (ground truth)
- Unread and priority email counts

### 📁 Email Clusters  
- Clustered email groups with descriptive names
- Cluster statistics and sample emails
- One-click archive for entire clusters
- Individual email archive functionality

### 🗄️ Archived Emails
- View all archived emails by date
- Archive status tracking
- Easy reference for processed emails

## 🔧 Configuration

### Environment Variables (.env)

```env
# Demo Settings
DEMO_MODE=true
SYNTHETIC_EMAIL_COUNT=200

# Clustering Parameters
MIN_CLUSTERS=3
MAX_CLUSTERS=8
CLUSTER_SIMILARITY_THRESHOLD=0.3
```

### Customizing Demo Data

The synthetic email generator can be customized by editing category weights and templates in `src/inbox_triage/synthetic_emails.py`:

```python
self.email_categories = {
    "newsletters": {"weight": 0.25},  # 25% of emails
    "work_updates": {"weight": 0.20}, # 20% of emails
    # ... customize weights and templates
}
```

## 🔗 Gmail Integration (Production Ready)

### Enable Real Gmail Access

1. **Google Cloud Setup:**
   ```bash
   # Create Google Cloud project
   # Enable Gmail API
   # Create OAuth2 credentials
   ```

2. **Update Configuration:**
   ```env
   DEMO_MODE=false
   GMAIL_CLIENT_ID=your-client-id.googleusercontent.com
   GMAIL_CLIENT_SECRET=your-client-secret
   ```

3. **Uncomment Integration Code:**
   - Uncomment Gmail API imports in dependencies
   - Enable Gmail client code in clustering module
   - Add OAuth2 flow in dashboard

### Gmail API Scopes Required

```python
GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",    # Read emails
    "https://www.googleapis.com/auth/gmail.modify"      # Archive emails
]
```

## 🎯 Usage Examples

### Demo Mode (Current)

```bash
# Launch with synthetic data
uv run streamlit run app.py

# Features available:
# - 200 synthetic emails
# - Automatic clustering
# - Archive functionality
# - Cluster visualization
```

### Production Mode (When Gmail Enabled)

```bash
# Set DEMO_MODE=false in .env
# Configure Gmail OAuth2 credentials
# Restart application for Gmail integration
```

## 📈 Clustering Quality

The system includes several quality measures:

**Automatic Cluster Detection:**
- Elbow method for optimal K selection
- Minimum 3 clusters, maximum 8 clusters
- Similarity threshold tuning

**Pattern Recognition:**
- Predefined patterns for common email types
- Keyword-based cluster identification
- Sender domain analysis for grouping

**Validation Metrics:**
- Ground truth comparison (demo mode)
- Cluster size distribution analysis
- Within-cluster similarity measurement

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

# Test synthetic data generation
uv run python -c "
from src.inbox_triage.synthetic_emails import synthetic_email_generator
emails = synthetic_email_generator.generate_emails(50)
print(f'Generated {len(emails)} emails')
"

# Test clustering algorithm
uv run python -c "
from src.inbox_triage.synthetic_emails import synthetic_email_generator
from src.inbox_triage.clustering import email_clusterer
emails = synthetic_email_generator.generate_emails(100)
clusters = email_clusterer.cluster_emails(emails)
print(f'Created {len(clusters)} clusters')
"
```

## 🔍 Algorithm Details

### Text Preprocessing Pipeline

1. **Email Content Extraction**
   - Subject line analysis
   - Body content processing
   - Sender domain extraction

2. **Text Cleaning**
   - Email address removal
   - URL and link removal  
   - Special character normalization
   - Stopword filtering

3. **Feature Engineering**
   - TF-IDF vectorization
   - N-gram feature extraction
   - Dimensionality optimization

### Clustering Process

1. **Feature Matrix Creation**
   - Combined text features (subject + body + domain)
   - TF-IDF transformation with 1000 max features
   - Sparse matrix optimization

2. **Optimal K Detection**
   - Elbow method implementation
   - Inertia improvement analysis
   - Configurable cluster range (3-8)

3. **K-Means Application**
   - Cosine similarity distance metric
   - Random state for reproducibility
   - Multiple initialization runs

4. **Cluster Post-Processing**
   - Pattern-based naming
   - Statistics calculation
   - Size-based sorting

## 🚨 Troubleshooting

### Common Issues

**NLTK Data Missing:**
```bash
# NLTK data downloads automatically, but if issues occur:
python -c "import nltk; nltk.download('punkt'); nltk.download('stopwords')"
```

**Clustering Fails:**
- Check minimum email count (needs ≥3 emails)
- Verify email content is not empty
- Check clustering parameters in settings

**Dashboard Not Loading:**
- Ensure all dependencies installed: `uv sync`
- Check Streamlit version compatibility
- Verify synthetic data generation completed

### Performance Optimization

**Large Email Sets:**
- Adjust `max_features` in TF-IDF vectorizer
- Implement batch processing for >1000 emails
- Consider dimensionality reduction (PCA/SVD)

**Memory Usage:**
- Monitor feature matrix size
- Implement sparse matrix operations
- Use incremental clustering for very large datasets

## 📄 License

MIT License - Built for the Buildathon project demonstration.

## 🎯 Next Steps

This demo proves the core email clustering concept. For production deployment:

1. **Gmail Integration**: Full OAuth2 flow and API integration
2. **Advanced Clustering**: Hierarchical clustering, topic modeling
3. **User Learning**: Personalized cluster preferences and feedback
4. **Performance**: Incremental clustering for large inboxes
5. **Security**: Email privacy controls and data encryption

---

**Inbox Triage Assistant** - Transform email chaos into organized, actionable clusters 📧✨