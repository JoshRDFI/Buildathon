"""Inbox Triage Assistant - Streamlit Dashboard.

Main dashboard for displaying clustered emails with one-click archive functionality.
Uses synthetic email data for demonstration purposes.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import logging
import sys
import os
from typing import List, Dict, Any

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.inbox_triage.settings import settings
from src.inbox_triage.synthetic_emails import synthetic_email_generator
from src.inbox_triage.clustering import email_clusterer

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title="Inbox Triage Assistant",
    page_icon="📧",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .cluster-card {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
        border-left: 4px solid #007bff;
    }
    .email-item {
        background-color: #ffffff;
        padding: 0.75rem;
        border-radius: 0.3rem;
        margin: 0.3rem 0;
        border: 1px solid #e9ecef;
    }
    .email-item.unread {
        border-left: 3px solid #ffc107;
        font-weight: bold;
    }
    .email-item.high-priority {
        border-left: 3px solid #dc3545;
    }
    .cluster-header {
        font-size: 1.2rem;
        font-weight: bold;
        color: #495057;
    }
    .archive-button {
        background-color: #28a745;
        color: white;
        border: none;
        padding: 0.5rem 1rem;
        border-radius: 0.25rem;
        cursor: pointer;
    }
    .stats-metric {
        text-align: center;
        padding: 0.5rem;
        background-color: #e9ecef;
        border-radius: 0.25rem;
        margin: 0.25rem;
    }
</style>
""", unsafe_allow_html=True)


def initialize_demo_data():
    """Initialize demo email data and clustering."""
    # Check if we already have data in session state
    if "emails" not in st.session_state or st.session_state.get("regenerate_data", False):
        st.info("🔄 Generating synthetic emails and performing clustering...")
        
        with st.spinner("Creating 200 synthetic emails..."):
            # Generate synthetic emails
            emails = synthetic_email_generator.generate_emails(settings.SYNTHETIC_EMAIL_COUNT)
            st.session_state.emails = emails
            
            # Get statistics
            stats = synthetic_email_generator.get_statistics(emails)
            st.session_state.email_stats = stats
            
            # Perform clustering
            clusters = email_clusterer.cluster_emails(emails)
            st.session_state.clusters = clusters
            
            # Get clustering stats
            clustering_stats = email_clusterer.get_clustering_stats()
            st.session_state.clustering_stats = clustering_stats
            
            # Reset regenerate flag
            st.session_state.regenerate_data = False
            
            st.success(f"✅ Generated {len(emails)} emails in {len(clusters)} clusters!")
            st.rerun()


def display_overview():
    """Display overview of email clustering results."""
    st.header("📊 Inbox Overview")
    
    if "clustering_stats" not in st.session_state:
        st.warning("No clustering data available. Please generate demo data.")
        return
    
    stats = st.session_state.clustering_stats
    email_stats = st.session_state.email_stats
    
    # Display main metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Emails", stats["total_emails"])
    
    with col2:
        st.metric("Email Clusters", stats["total_clusters"])
    
    with col3:
        unread_pct = (stats["total_unread"] / stats["total_emails"] * 100) if stats["total_emails"] > 0 else 0
        st.metric("Unread Emails", f"{unread_pct:.1f}%", f"{stats['total_unread']} emails")
    
    with col4:
        st.metric("High Priority", stats["total_high_priority"])
    
    # Cluster distribution chart
    st.subheader("📈 Cluster Distribution")
    
    cluster_names = list(stats["cluster_distribution"].keys())
    cluster_sizes = list(stats["cluster_distribution"].values())
    
    fig_bar = px.bar(
        x=cluster_names,
        y=cluster_sizes,
        title="Emails per Cluster",
        labels={"x": "Cluster", "y": "Number of Emails"}
    )
    fig_bar.update_layout(height=400, xaxis_tickangle=-45)
    st.plotly_chart(fig_bar, use_container_width=True)
    
    # Email categories pie chart
    st.subheader("📂 Email Categories (Ground Truth)")
    category_dist = email_stats.get("category_distribution", {})
    
    if category_dist:
        fig_pie = go.Figure(data=[go.Pie(
            labels=list(category_dist.keys()),
            values=list(category_dist.values()),
            hole=0.3
        )])
        fig_pie.update_traces(textposition='inside', textinfo='percent+label')
        fig_pie.update_layout(height=400, title="Original Email Categories")
        st.plotly_chart(fig_pie, use_container_width=True)


def display_clusters():
    """Display clustered emails with archive functionality."""
    st.header("📁 Email Clusters")
    
    if "clusters" not in st.session_state:
        st.warning("No cluster data available. Please generate demo data.")
        return
    
    clusters = st.session_state.clusters
    
    # Cluster summary
    st.subheader("Cluster Summary")
    summary_cols = st.columns(len(clusters))
    
    for i, cluster in enumerate(clusters):
        with summary_cols[i % len(summary_cols)]:
            unread = cluster["stats"]["unread_count"]
            total = cluster["stats"]["size"]
            st.markdown(f"""
            <div class="stats-metric">
                <div style="font-size: 0.9rem; color: #6c757d;">{cluster['name']}</div>
                <div style="font-size: 1.2rem; font-weight: bold;">{total}</div>
                <div style="font-size: 0.8rem; color: #ffc107;">{unread} unread</div>
            </div>
            """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Display each cluster
    for cluster_idx, cluster in enumerate(clusters):
        st.subheader(f"{cluster['name']} ({cluster['stats']['size']} emails)")
        
        # Cluster actions
        col1, col2, col3 = st.columns([2, 1, 1])
        
        with col1:
            st.write(f"**Unread:** {cluster['stats']['unread_count']} | **High Priority:** {cluster['stats']['priority_high']}")
        
        with col2:
            if st.button(f"📁 Archive All", key=f"archive_cluster_{cluster_idx}"):
                archive_cluster(cluster_idx)
        
        with col3:
            show_details = st.checkbox("Show Details", key=f"details_{cluster_idx}")
        
        # Display emails in cluster
        emails = cluster["emails"]
        
        if show_details:
            # Show all emails with full details
            for email_idx, email in enumerate(emails[:20]):  # Limit to 20 for performance
                display_email_card(email, f"{cluster_idx}_{email_idx}", show_full=True)
        else:
            # Show condensed view
            st.markdown(f"**Sample emails from this cluster:**")
            for email_idx, email in enumerate(emails[:5]):  # Show top 5 emails
                display_email_card(email, f"{cluster_idx}_{email_idx}", show_full=False)
            
            if len(emails) > 5:
                st.caption(f"... and {len(emails) - 5} more emails")
        
        st.markdown("---")


def display_email_card(email: Dict[str, Any], key_suffix: str, show_full: bool = False):
    """Display a single email as a card."""
    is_unread = not email.get("is_read", False)
    is_archived = email.get("is_archived", False)
    is_high_priority = email.get("priority") == "high"
    
    # Skip archived emails
    if is_archived:
        return
    
    # Determine card styling
    card_class = "email-item"
    if is_unread:
        card_class += " unread"
    elif is_high_priority:
        card_class += " high-priority"
    
    # Format timestamp
    timestamp = email.get("timestamp", datetime.now())
    if isinstance(timestamp, datetime):
        time_str = timestamp.strftime("%Y-%m-%d %H:%M")
        days_ago = (datetime.now() - timestamp).days
        if days_ago == 0:
            relative_time = "Today"
        elif days_ago == 1:
            relative_time = "Yesterday" 
        else:
            relative_time = f"{days_ago} days ago"
    else:
        time_str = str(timestamp)
        relative_time = "Unknown"
    
    # Email content
    sender = email.get("sender", "Unknown")
    subject = email.get("subject", "No Subject")
    
    if show_full:
        body = email.get("body", "No content")
        body_preview = body[:200] + "..." if len(body) > 200 else body
        
        # Full email display
        with st.container():
            col1, col2 = st.columns([4, 1])
            
            with col1:
                st.markdown(f"""
                <div class="{card_class}">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
                        <strong style="color: #495057;">{sender}</strong>
                        <small style="color: #6c757d;">{relative_time}</small>
                    </div>
                    <div style="font-size: 1.1rem; margin-bottom: 0.5rem; color: #212529;">
                        {subject}
                    </div>
                    <div style="color: #6c757d; font-size: 0.9rem; line-height: 1.4;">
                        {body_preview}
                    </div>
                    <div style="margin-top: 0.5rem; font-size: 0.8rem; color: #adb5bd;">
                        Priority: {email.get('priority', 'normal').title()} | 
                        Category: {email.get('category', 'unknown').title()}
                    </div>
                </div>
                """, unsafe_allow_html=True)
            
            with col2:
                if st.button("🗄️", key=f"archive_email_{key_suffix}", help="Archive this email"):
                    archive_email(email["id"])
    else:
        # Condensed email display
        st.markdown(f"""
        <div class="{card_class}">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <strong>{sender}</strong>
                    <div style="color: #6c757d; font-size: 0.9rem;">{subject}</div>
                </div>
                <small style="color: #adb5bd;">{relative_time}</small>
            </div>
        </div>
        """, unsafe_allow_html=True)


def archive_email(email_id: str):
    """Archive a single email."""
    if "emails" in st.session_state:
        for email in st.session_state.emails:
            if email["id"] == email_id:
                email["is_archived"] = True
                break
        
        # Recalculate clusters without archived emails
        active_emails = [e for e in st.session_state.emails if not e.get("is_archived", False)]
        clusters = email_clusterer.cluster_emails(active_emails)
        st.session_state.clusters = clusters
        st.session_state.clustering_stats = email_clusterer.get_clustering_stats()
        
        st.success(f"📁 Email {email_id} archived!")
        st.rerun()


def archive_cluster(cluster_idx: int):
    """Archive all emails in a cluster."""
    if "clusters" in st.session_state:
        cluster = st.session_state.clusters[cluster_idx]
        
        # Archive all emails in the cluster
        archived_count = 0
        for email in cluster["emails"]:
            if not email.get("is_archived", False):
                email["is_archived"] = True
                archived_count += 1
        
        # Recalculate clusters without archived emails
        active_emails = [e for e in st.session_state.emails if not e.get("is_archived", False)]
        clusters = email_clusterer.cluster_emails(active_emails)
        st.session_state.clusters = clusters
        st.session_state.clustering_stats = email_clusterer.get_clustering_stats()
        
        st.success(f"📁 Archived {archived_count} emails from cluster: {cluster['name']}")
        st.rerun()


def display_archived_emails():
    """Display archived emails."""
    st.header("🗄️ Archived Emails")
    
    if "emails" not in st.session_state:
        st.warning("No email data available.")
        return
    
    archived_emails = [e for e in st.session_state.emails if e.get("is_archived", False)]
    
    if not archived_emails:
        st.info("No archived emails yet. Archive some emails from the clusters view!")
        return
    
    st.write(f"**{len(archived_emails)} archived emails**")
    
    # Group archived emails by date
    archived_by_date = {}
    for email in archived_emails:
        timestamp = email.get("timestamp", datetime.now())
        if isinstance(timestamp, datetime):
            date_key = timestamp.strftime("%Y-%m-%d")
        else:
            date_key = "Unknown"
        
        if date_key not in archived_by_date:
            archived_by_date[date_key] = []
        archived_by_date[date_key].append(email)
    
    # Display archived emails by date
    for date_key in sorted(archived_by_date.keys(), reverse=True):
        st.subheader(f"📅 {date_key}")
        date_emails = archived_by_date[date_key]
        
        for email in date_emails:
            sender = email.get("sender", "Unknown")
            subject = email.get("subject", "No Subject")
            category = email.get("category", "unknown").title()
            
            st.markdown(f"""
            <div class="email-item">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <strong>{sender}</strong>
                        <div style="color: #6c757d;">{subject}</div>
                        <small style="color: #adb5bd;">Category: {category}</small>
                    </div>
                    <span style="background-color: #28a745; color: white; padding: 0.2rem 0.5rem; border-radius: 0.2rem; font-size: 0.8rem;">
                        ARCHIVED
                    </span>
                </div>
            </div>
            """, unsafe_allow_html=True)


def main():
    """Main application."""
    st.title("📧 Inbox Triage Assistant")
    st.caption("Intelligent email clustering for better inbox management (Demo with synthetic data)")
    
    # Initialize demo data
    initialize_demo_data()
    
    # Sidebar navigation
    st.sidebar.title("📋 Navigation")
    page = st.sidebar.selectbox(
        "Select View",
        ["📊 Overview", "📁 Email Clusters", "🗄️ Archived Emails"]
    )
    
    # Demo information
    st.sidebar.markdown("---")
    st.sidebar.markdown("**📧 Demo Information**")
    st.sidebar.info(f"""
    **Demo Dataset:**
    • {settings.SYNTHETIC_EMAIL_COUNT} synthetic emails
    • 6 email categories
    • Smart clustering algorithm
    • One-click archive functionality
    
    **Clustering Range:**
    • Min clusters: {settings.MIN_CLUSTERS}
    • Max clusters: {settings.MAX_CLUSTERS}
    """)
    
    # Control buttons
    if st.sidebar.button("🔄 Regenerate Demo Data"):
        st.session_state.regenerate_data = True
        st.rerun()
    
    # Gmail integration info
    st.sidebar.markdown("---")
    st.sidebar.markdown("**🔗 Gmail Integration**")
    st.sidebar.markdown("""
    **To enable real Gmail:**
    1. Set up Google Cloud project
    2. Enable Gmail API
    3. Add OAuth2 credentials to .env
    4. Uncomment Gmail code
    
    *Currently using synthetic data for demo*
    """)
    
    # Display selected page
    if page == "📊 Overview":
        display_overview()
    elif page == "📁 Email Clusters":
        display_clusters()
    elif page == "🗄️ Archived Emails":
        display_archived_emails()
    
    # Footer stats
    if "emails" in st.session_state and "clusters" in st.session_state:
        total_emails = len(st.session_state.emails)
        archived_count = sum(1 for e in st.session_state.emails if e.get("is_archived", False))
        active_count = total_emails - archived_count
        
        st.sidebar.markdown("---")
        st.sidebar.markdown("**📈 Statistics**")
        st.sidebar.markdown(f"Total Emails: {total_emails}")
        st.sidebar.markdown(f"Active: {active_count}")
        st.sidebar.markdown(f"Archived: {archived_count}")


if __name__ == "__main__":
    main()