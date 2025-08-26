import os, datetime
import streamlit as st
import pandas as pd
from src.embeddings import embed_chunks
from src.db import connect, init_db
from src.vsearch import search_vectors

st.set_page_config(page_title='Codebase Time Machine', layout='wide')
st.title('🕰️ Codebase Time Machine (SQLite)')

DB_PATH = os.getenv('DB_PATH', 'ctm.db')
st.caption(f'DB: {DB_PATH}')
conn = connect(); init_db(conn)

# Sidebar for navigation
page = st.sidebar.selectbox(
    "Navigation",
    ["Search", "Repository Overview", "Analytics"]
)

if page == "Search":
    st.header("🔍 Semantic Search")
    
    # Get available repositories
    repos = conn.execute('SELECT DISTINCT repo_id FROM commits').fetchall()
    repo_options = [r['repo_id'] for r in repos] if repos else []
    
    if repo_options:
        repo_id = st.selectbox('Select Repository', repo_options)
    else:
        repo_id = st.text_input('Repo ID (e.g., owner/name or local-id)', '')
    
    query = st.text_input("Ask a question (e.g., 'How did auth evolve?')", '')
    
    col1, col2 = st.columns(2)
    with col1:
        date_from = st.date_input('From', datetime.date(2000,1,1))
    with col2:
        date_to = st.date_input('To', datetime.date.today())
    
    if st.button('Search') and repo_id and query:
        with st.spinner('Searching...'):
            qvec = embed_chunks([query])[0]
            top = search_vectors(conn, repo_id=repo_id, kind='commit', qvec=qvec, topk=25)
            
            st.subheader('Relevant Commits')
            for cid, score in top:
                row = conn.execute('SELECT * FROM commits WHERE id=?', (cid,)).fetchone()
                if not row: continue
                msg_first = (row['message'] or '').splitlines()[0]
                
                # Create a card-like display
                with st.container():
                    col1, col2 = st.columns([1, 4])
                    with col1:
                        st.metric("Score", f"{score:.3f}")
                    with col2:
                        st.markdown(f"**{cid[:7]}** — {msg_first}")
                        st.caption(f"{row['committed_date']} • {row['author_name']}")
                        
                        with st.expander('Files & Stats'):
                            files = conn.execute('SELECT path, change_type, lines_added, lines_deleted FROM commit_files WHERE commit_id=?', (cid,)).fetchall()
                            if files:
                                df = pd.DataFrame([dict(f) for f in files])
                                st.dataframe(df)
                            st.json({'stats': {'insertions': row['insertions'], 'deletions': row['deletions']}})
                st.divider()

elif page == "Repository Overview":
    st.header("📊 Repository Overview")
    
    # Get available repositories
    repos = conn.execute('SELECT DISTINCT repo_id FROM commits').fetchall()
    repo_options = [r['repo_id'] for r in repos] if repos else []
    
    if repo_options:
        repo_id = st.selectbox('Select Repository', repo_options)
        
        # Repository statistics
        stats = conn.execute('''
            SELECT 
                COUNT(*) as total_commits,
                COUNT(DISTINCT author_name) as unique_authors,
                MIN(committed_date) as first_commit,
                MAX(committed_date) as last_commit,
                SUM(insertions) as total_insertions,
                SUM(deletions) as total_deletions
            FROM commits 
            WHERE repo_id = ?
        ''', (repo_id,)).fetchone()
        
        if stats:
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Commits", stats['total_commits'])
                st.metric("Unique Authors", stats['unique_authors'])
            with col2:
                st.metric("Total Insertions", stats['total_insertions'])
                st.metric("Total Deletions", stats['total_deletions'])
            with col3:
                st.metric("First Commit", stats['first_commit'][:10] if stats['first_commit'] else "N/A")
                st.metric("Last Commit", stats['last_commit'][:10] if stats['last_commit'] else "N/A")
            
            # Top authors
            st.subheader("Top Contributors")
            authors = conn.execute('''
                SELECT author_name, COUNT(*) as commit_count, 
                       SUM(insertions) as total_insertions, SUM(deletions) as total_deletions
                FROM commits 
                WHERE repo_id = ? 
                GROUP BY author_name 
                ORDER BY commit_count DESC 
                LIMIT 10
            ''', (repo_id,)).fetchall()
            
            if authors:
                df = pd.DataFrame([dict(a) for a in authors])
                st.dataframe(df)
    else:
        st.info("No repositories indexed yet. Use the indexing script to add repositories.")

elif page == "Analytics":
    st.header("📈 Analytics")
    
    # Get available repositories
    repos = conn.execute('SELECT DISTINCT repo_id FROM commits').fetchall()
    repo_options = [r['repo_id'] for r in repos] if repos else []
    
    if repo_options:
        repo_id = st.selectbox('Select Repository for Analytics', repo_options)
        
        # Commit activity over time
        st.subheader("Commit Activity Over Time")
        activity = conn.execute('''
            SELECT DATE(committed_date) as date, COUNT(*) as commits
            FROM commits 
            WHERE repo_id = ? 
            GROUP BY DATE(committed_date)
            ORDER BY date
        ''', (repo_id,)).fetchall()
        
        if activity:
            df = pd.DataFrame([dict(a) for a in activity])
            st.line_chart(df.set_index('date'))
        
        # File change statistics
        st.subheader("Most Changed Files")
        files = conn.execute('''
            SELECT path, COUNT(*) as change_count,
                   SUM(lines_added) as total_added,
                   SUM(lines_deleted) as total_deleted
            FROM commit_files cf
            JOIN commits c ON cf.commit_id = c.id
            WHERE c.repo_id = ?
            GROUP BY path
            ORDER BY change_count DESC
            LIMIT 20
        ''', (repo_id,)).fetchall()
        
        if files:
            df = pd.DataFrame([dict(f) for f in files])
            st.dataframe(df)
    else:
        st.info("No repositories indexed yet. Use the indexing script to add repositories.")
