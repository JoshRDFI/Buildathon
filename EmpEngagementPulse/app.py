"""Employee Engagement Pulse - Streamlit Dashboard.

Main dashboard for displaying sentiment analysis and team insights
from Slack messages (using synthetic data for demo).
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date, timedelta
import logging
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.pulse.settings import settings
from src.pulse.database import db
from src.pulse.synthetic_data import synthetic_generator
from src.pulse.sentiment import sentiment_analyzer
from src.pulse.aggregator import pulse_aggregator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title="Employee Engagement Pulse",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .positive-sentiment { color: #00b894; }
    .negative-sentiment { color: #d63031; }
    .neutral-sentiment { color: #636e72; }
    .burnout-high { color: #d63031; font-weight: bold; }
    .burnout-medium { color: #fdcb6e; font-weight: bold; }
    .burnout-low { color: #00b894; font-weight: bold; }
</style>
""", unsafe_allow_html=True)


def initialize_demo_data():
    """Initialize demo data if needed."""
    if not db.connect():
        st.error("Failed to connect to local MongoDB. Please ensure MongoDB is running locally.")
        st.info("To start MongoDB locally: `mongod` or `brew services start mongodb-community`")
        st.stop()
    
    # Check if we have data
    messages = db.get_messages(limit=5)
    
    if len(messages) < 5:
        st.info("🔄 Initializing demo data...")
        with st.spinner("Generating synthetic messages and analyzing sentiment..."):
            # Generate synthetic messages
            synthetic_messages = synthetic_generator.generate_messages()
            
            # Analyze sentiment
            analyzed_messages = sentiment_analyzer.batch_analyze_messages(synthetic_messages)
            
            # Store in database
            for msg in analyzed_messages:
                db.insert_message(msg)
            
            # Process aggregations
            pulse_aggregator.process_daily_aggregation()
            
            st.success(f"✅ Initialized with {len(analyzed_messages)} synthetic messages!")
            st.rerun()


def display_overview():
    """Display overview metrics."""
    st.header("📊 Team Sentiment Overview")
    
    # Get recent messages
    messages = db.get_messages(limit=100)
    
    if not messages:
        st.warning("No message data available. Please initialize demo data.")
        return
    
    # Calculate overall metrics
    sentiments = [msg.get("final_sentiment", 0.0) for msg in messages if "final_sentiment" in msg]
    
    if not sentiments:
        st.warning("No sentiment analysis data available.")
        return
    
    avg_sentiment = sum(sentiments) / len(sentiments)
    positive_count = sum(1 for s in sentiments if s > 0.2)
    negative_count = sum(1 for s in sentiments if s < -0.2)
    neutral_count = len(sentiments) - positive_count - negative_count
    
    # Display metrics in columns
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        sentiment_color = "🟢" if avg_sentiment > 0.1 else "🟡" if avg_sentiment > -0.1 else "🔴"
        st.metric(
            "Overall Sentiment",
            f"{avg_sentiment:.2f}",
            help=f"{sentiment_color} Average sentiment score (-1.0 to 1.0)"
        )
    
    with col2:
        st.metric("Total Messages", len(messages))
    
    with col3:
        positive_pct = (positive_count / len(sentiments)) * 100
        st.metric("Positive Messages", f"{positive_pct:.1f}%", f"{positive_count} messages")
    
    with col4:
        negative_pct = (negative_count / len(sentiments)) * 100
        st.metric("Negative Messages", f"{negative_pct:.1f}%", f"{negative_count} messages")
    
    # Sentiment distribution chart
    st.subheader("Sentiment Distribution")
    
    fig_pie = go.Figure(data=[go.Pie(
        labels=["Positive", "Neutral", "Negative"],
        values=[positive_count, neutral_count, negative_count],
        colors=["#00b894", "#74b9ff", "#d63031"]
    )])
    fig_pie.update_traces(textposition='inside', textinfo='percent+label')
    fig_pie.update_layout(height=400)
    
    st.plotly_chart(fig_pie, use_container_width=True)


def display_sentiment_timeline():
    """Display sentiment over time."""
    st.header("📈 Sentiment Timeline")
    
    messages = db.get_messages(limit=100)
    
    if not messages:
        st.warning("No message data available.")
        return
    
    # Convert to DataFrame
    df_data = []
    for msg in messages:
        if "final_sentiment" in msg and "timestamp" in msg:
            df_data.append({
                "timestamp": msg["timestamp"],
                "sentiment": msg["final_sentiment"],
                "user_name": msg.get("user_name", "Unknown"),
                "channel": msg.get("channel", "#unknown"),
                "text": msg.get("text", "")[:100] + "..." if len(msg.get("text", "")) > 100 else msg.get("text", "")
            })
    
    if not df_data:
        st.warning("No sentiment timeline data available.")
        return
    
    df = pd.DataFrame(df_data)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp")
    
    # Create timeline chart
    fig = px.scatter(
        df,
        x="timestamp",
        y="sentiment",
        color="user_name",
        hover_data=["channel", "text"],
        title="Sentiment Over Time",
        labels={"sentiment": "Sentiment Score", "timestamp": "Time"}
    )
    
    # Add trend line
    fig.add_hline(y=0, line_dash="dash", line_color="gray", annotation_text="Neutral")
    fig.add_hline(y=0.2, line_dash="dot", line_color="green", annotation_text="Positive Threshold")
    fig.add_hline(y=-0.2, line_dash="dot", line_color="red", annotation_text="Negative Threshold")
    
    fig.update_layout(height=500)
    st.plotly_chart(fig, use_container_width=True)


def display_team_breakdown():
    """Display team member breakdown."""
    st.header("👥 Team Member Analysis")
    
    messages = db.get_messages(limit=100)
    
    if not messages:
        st.warning("No message data available.")
        return
    
    # Group by user
    user_stats = {}
    for msg in messages:
        user_id = msg.get("user_id", "unknown")
        user_name = msg.get("user_name", "Unknown")
        sentiment = msg.get("final_sentiment", 0.0)
        
        if user_id not in user_stats:
            user_stats[user_id] = {
                "name": user_name,
                "role": msg.get("user_role", "Unknown"),
                "message_count": 0,
                "total_sentiment": 0.0,
                "sentiments": []
            }
        
        user_stats[user_id]["message_count"] += 1
        user_stats[user_id]["total_sentiment"] += sentiment
        user_stats[user_id]["sentiments"].append(sentiment)
    
    # Create user summary
    for user_id, stats in user_stats.items():
        if stats["message_count"] > 0:
            stats["avg_sentiment"] = stats["total_sentiment"] / stats["message_count"]
    
    # Display user cards
    cols = st.columns(2)
    for i, (user_id, stats) in enumerate(user_stats.items()):
        with cols[i % 2]:
            avg_sent = stats["avg_sentiment"]
            sentiment_emoji = "🟢" if avg_sent > 0.1 else "🟡" if avg_sent > -0.1 else "🔴"
            
            st.markdown(f"""
            <div class="metric-card">
                <h4>{sentiment_emoji} {stats['name']}</h4>
                <p><strong>Role:</strong> {stats['role']}</p>
                <p><strong>Messages:</strong> {stats['message_count']}</p>
                <p><strong>Avg Sentiment:</strong> {avg_sent:.2f}</p>
            </div>
            """, unsafe_allow_html=True)


def display_channel_analysis():
    """Display channel-based analysis."""
    st.header("💬 Channel Analysis")
    
    messages = db.get_messages(limit=100)
    
    if not messages:
        st.warning("No message data available.")
        return
    
    # Group by channel
    channel_stats = {}
    for msg in messages:
        channel = msg.get("channel", "#unknown")
        sentiment = msg.get("final_sentiment", 0.0)
        
        if channel not in channel_stats:
            channel_stats[channel] = {
                "message_count": 0,
                "total_sentiment": 0.0,
                "sentiments": []
            }
        
        channel_stats[channel]["message_count"] += 1
        channel_stats[channel]["total_sentiment"] += sentiment
        channel_stats[channel]["sentiments"].append(sentiment)
    
    # Calculate averages
    for channel, stats in channel_stats.items():
        if stats["message_count"] > 0:
            stats["avg_sentiment"] = stats["total_sentiment"] / stats["message_count"]
    
    # Create DataFrame for chart
    chart_data = []
    for channel, stats in channel_stats.items():
        chart_data.append({
            "Channel": channel,
            "Messages": stats["message_count"],
            "Avg Sentiment": stats["avg_sentiment"]
        })
    
    df_channels = pd.DataFrame(chart_data)
    
    # Create bar chart
    fig = px.bar(
        df_channels,
        x="Channel",
        y="Avg Sentiment",
        color="Avg Sentiment",
        color_continuous_scale=["red", "yellow", "green"],
        title="Average Sentiment by Channel"
    )
    fig.add_hline(y=0, line_dash="dash", line_color="gray")
    fig.update_layout(height=400)
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Channel details table
    st.subheader("Channel Details")
    st.dataframe(df_channels, use_container_width=True)


def display_recent_messages():
    """Display recent messages with sentiment."""
    st.header("📝 Recent Messages")
    
    messages = db.get_messages(limit=20)
    
    if not messages:
        st.warning("No messages available.")
        return
    
    for msg in messages:
        sentiment = msg.get("final_sentiment", 0.0)
        sentiment_class = "positive-sentiment" if sentiment > 0.1 else "negative-sentiment" if sentiment < -0.1 else "neutral-sentiment"
        sentiment_emoji = "😊" if sentiment > 0.1 else "😐" if sentiment > -0.1 else "😟"
        
        timestamp = msg.get("timestamp", datetime.now())
        if isinstance(timestamp, datetime):
            time_str = timestamp.strftime("%Y-%m-%d %H:%M")
        else:
            time_str = str(timestamp)
        
        st.markdown(f"""
        <div class="metric-card">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <strong>{msg.get('user_name', 'Unknown')} in {msg.get('channel', '#unknown')}</strong>
                <span class="{sentiment_class}">{sentiment_emoji} {sentiment:.2f}</span>
            </div>
            <p style="margin: 0.5rem 0;">{msg.get('text', 'No text')}</p>
            <small style="color: #636e72;">{time_str}</small>
        </div>
        """, unsafe_allow_html=True)


def main():
    """Main dashboard application."""
    st.title("📊 Employee Engagement Pulse")
    st.caption("Slack sentiment analysis dashboard (Demo with synthetic data)")
    
    # Initialize demo data
    initialize_demo_data()
    
    # Sidebar navigation
    st.sidebar.title("Navigation")
    page = st.sidebar.selectbox(
        "Select View",
        ["Overview", "Sentiment Timeline", "Team Analysis", "Channel Analysis", "Recent Messages"]
    )
    
    # Display demo info
    st.sidebar.markdown("---")
    st.sidebar.markdown("**Demo Information**")
    st.sidebar.info("""
    This demo uses synthetic Slack messages:
    - 4 team members
    - 40 total messages
    - Mixed sentiment patterns
    - Local MongoDB storage
    """)
    
    if st.sidebar.button("🔄 Regenerate Demo Data"):
        # Clear existing data and regenerate
        if db.messages:
            db.messages.drop()
        if db.daily_agg:
            db.daily_agg.drop()
        st.rerun()
    
    # Display selected page
    if page == "Overview":
        display_overview()
    elif page == "Sentiment Timeline":
        display_sentiment_timeline()
    elif page == "Team Analysis":
        display_team_breakdown()
    elif page == "Channel Analysis":
        display_channel_analysis()
    elif page == "Recent Messages":
        display_recent_messages()
    
    # Footer
    st.sidebar.markdown("---")
    st.sidebar.markdown("**Settings**")
    st.sidebar.markdown(f"MongoDB: {'✅ Connected' if db.client else '❌ Disconnected'}")
    st.sidebar.markdown(f"Demo Mode: {'✅ Enabled' if settings.DEMO_MODE else '❌ Disabled'}")


if __name__ == "__main__":
    main()