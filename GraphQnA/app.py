import os
import sys
import streamlit as st
import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import List, Optional

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from db_sqlite import connect, init_db, get_chunk_by_id, get_docs_by_corpus
from embeddings import embed_single
from vsearch import topk_for_query
from graph import (
    neighborhood, 
    get_concept_by_name, 
    get_all_concepts, 
    search_concepts,
    get_graph_stats,
    test_connection
)
from llm import answer_question
from ingest import ingest

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="GraphQnA - Universal Knowledge-Graph Builder",
    page_icon="🕸️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .chunk-box {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 0.5rem;
        border: 1px solid #dee2e6;
        margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if "corpus_id" not in st.session_state:
    st.session_state.corpus_id = "corpus1"
if "neo4j_connected" not in st.session_state:
    st.session_state.neo4j_connected = test_connection()

# Main header
st.markdown('<h1 class="main-header">🕸️ Universal Knowledge-Graph Builder</h1>', unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.header("Configuration")
    
    # Corpus ID
    corpus_id = st.text_input("Corpus ID", value=st.session_state.corpus_id)
    if corpus_id != st.session_state.corpus_id:
        st.session_state.corpus_id = corpus_id
    
    # Neo4j connection status
    if st.session_state.neo4j_connected:
        st.success("✅ Neo4j Connected")
    else:
        st.error("❌ Neo4j Not Connected")
        if st.button("Test Connection"):
            st.session_state.neo4j_connected = test_connection()
            st.rerun()
    
    # Database stats
    try:
        conn = connect()
        init_db(conn)
        
        # Get stats
        doc_count = conn.execute(
            "SELECT COUNT(*) FROM docs WHERE corpus_id = ?", 
            (corpus_id,)
        ).fetchone()[0]
        
        chunk_count = conn.execute(
            "SELECT COUNT(*) FROM chunks c JOIN docs d ON c.doc_id = d.id WHERE d.corpus_id = ?", 
            (corpus_id,)
        ).fetchone()[0]
        
        vector_count = conn.execute(
            "SELECT COUNT(*) FROM vectors WHERE corpus_id = ?", 
            (corpus_id,)
        ).fetchone()[0]
        
        conn.close()
        
        st.subheader("Database Stats")
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Documents", doc_count)
        with col2:
            st.metric("Chunks", chunk_count)
        st.metric("Vectors", vector_count)
        
    except Exception as e:
        st.error(f"Database error: {e}")

# Main tabs
tab1, tab2, tab3, tab4 = st.tabs(["📚 Ingest", "🔍 Search", "🕸️ Graph", "❓ Q&A"])

# Tab 1: Ingest
with tab1:
    st.header("Document Ingestion")
    
    # Git Repository Processing
    st.subheader("🔗 Git Repository")
    repo_url = st.text_input(
        "Git Repository URL", 
        placeholder="https://github.com/username/repository.git",
        help="Enter a Git repository URL to clone and process"
    )
    
    if repo_url:
        col1, col2 = st.columns(2)
        with col1:
            branch = st.text_input("Branch (optional)", value="main", help="Branch to clone (default: main)")
        with col2:
            file_types = st.multiselect(
                "File Types to Process",
                options=[".txt", ".md", ".rst", ".py", ".js", ".html", ".css", ".json", ".xml", ".csv"],
                default=[".txt", ".md", ".py"],
                help="Select which file types to process from the repository"
            )
        
        if st.button("Clone and Process Repository") and repo_url:
            try:
                with st.spinner("Cloning repository..."):
                    # Create temporary directory for cloning
                    with tempfile.TemporaryDirectory() as temp_dir:
                        # Clone the repository
                        clone_cmd = ["git", "clone", "--depth", "1", "--branch", branch, repo_url, temp_dir]
                        result = subprocess.run(clone_cmd, capture_output=True, text=True, cwd=temp_dir)
                        
                        if result.returncode != 0:
                            st.error(f"Failed to clone repository: {result.stderr}")
                            st.stop()
                        
                        st.success("Repository cloned successfully!")
                        
                        # Find text files
                        text_files = []
                        for file_type in file_types:
                            text_files.extend(Path(temp_dir).rglob(f"*{file_type}"))
                        
                        if not text_files:
                            st.warning("No text files found in the repository")
                            st.stop()
                        
                        st.info(f"Found {len(text_files)} text files to process")
                        
                        # Process the files
                        with st.spinner("Processing repository files..."):
                            result = ingest(corpus_id, txt_dir=temp_dir)
                        
                        st.success(f"Processed {result['processed_files']} files with {result['total_chunks']} chunks")
                        st.rerun()
                        
            except Exception as e:
                st.error(f"Error processing repository: {e}")
    
    st.markdown("---")
    
    # Original ingestion options
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📁 Text Files")
        txt_dir = st.text_input("Text Directory Path", placeholder="/path/to/text/files")
        if st.button("Process Text Files") and txt_dir:
            if os.path.isdir(txt_dir):
                with st.spinner("Processing text files..."):
                    result = ingest(corpus_id, txt_dir=txt_dir)
                st.success(f"Processed {result['processed_files']} files with {result['total_chunks']} chunks")
                st.rerun()
            else:
                st.error("Directory not found")
    
    with col2:
        st.subheader("🌐 URLs")
        urls_text = st.text_area(
            "URLs (one per line)", 
            placeholder="https://example.com\nhttps://example.org",
            height=150
        )
        if st.button("Process URLs") and urls_text:
            urls = [url.strip() for url in urls_text.split('\n') if url.strip()]
            if urls:
                with st.spinner("Processing URLs..."):
                    result = ingest(corpus_id, urls=urls)
                st.success(f"Processed {result['processed_urls']} URLs with {result['total_chunks']} chunks")
                st.rerun()
            else:
                st.error("No valid URLs provided")

# Tab 2: Search
with tab2:
    st.header("Vector Search")
    
    # Search interface
    query = st.text_input("Search Query", placeholder="Enter your search query...")
    k_results = st.slider("Number of results", 5, 50, 15)
    
    if st.button("Search") and query:
        try:
            # Generate query embedding
            query_vector = embed_single(query)
            
            # Search
            conn = connect()
            results = topk_for_query(conn, corpus_id, query_vector, k=k_results)
            
            if results:
                st.subheader(f"Top {len(results)} Results")
                
                for i, (chunk_id, score) in enumerate(results):
                    chunk_data = get_chunk_by_id(conn, chunk_id % 10_000)
                    if chunk_data:
                        with st.expander(f"Result {i+1} (Score: {score:.3f}) - {chunk_data['title']}"):
                            st.write(f"**Source:** {chunk_data['uri']}")
                            st.write(f"**Text:** {chunk_data['text'][:500]}{'...' if len(chunk_data['text']) > 500 else ''}")
            else:
                st.info("No results found")
            
            conn.close()
            
        except Exception as e:
            st.error(f"Search error: {e}")

# Tab 3: Graph
with tab3:
    st.header("Knowledge Graph")
    
    if not st.session_state.neo4j_connected:
        st.warning("Neo4j connection required for graph features")
    else:
        # Graph stats
        try:
            stats = get_graph_stats()
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Nodes", stats.get('nodes', 0))
            with col2:
                st.metric("Relationships", stats.get('relationships', 0))
            with col3:
                st.metric("Node Types", stats.get('node_types', 0))
        except Exception as e:
            st.error(f"Error getting graph stats: {e}")
        
        # Concept search
        st.subheader("Concept Search")
        concept_query = st.text_input("Search concepts", placeholder="Enter concept name...")
        
        if concept_query:
            try:
                concepts = search_concepts(concept_query, limit=10)
                if concepts:
                    st.write("Found concepts:")
                    for concept in concepts:
                        st.write(f"- {concept['n']['name']} ({concept['n']['kind']})")
                else:
                    st.info("No concepts found")
            except Exception as e:
                st.error(f"Error searching concepts: {e}")
        
        # Neighborhood exploration
        st.subheader("Explore Neighborhood")
        concept_name = st.text_input("Concept name for neighborhood", placeholder="authentication")
        
        if st.button("Get Neighborhood") and concept_name:
            try:
                neighbors = neighborhood(concept_name, limit=20)
                if neighbors:
                    st.write(f"Neighborhood of '{concept_name}':")
                    for record in neighbors:
                        if 'r' in record and 'm' in record:
                            rel_type = record['r']['type']
                            target = record['m']['name']
                            confidence = record['r'].get('confidence', 'N/A')
                            st.write(f"- {concept_name} --[{rel_type}]--> {target} (conf: {confidence})")
                else:
                    st.info("No neighborhood found")
            except Exception as e:
                st.error(f"Error getting neighborhood: {e}")

# Tab 4: Q&A
with tab4:
    st.header("Question & Answer")
    
    # Q&A interface
    question = st.text_input("Ask a question", placeholder="How does authentication relate to OAuth?")
    concept_hint = st.text_input("Concept focus (optional)", placeholder="authentication")
    
    if st.button("Get Answer") and question:
        try:
            # Get relevant chunks
            query_vector = embed_single(question)
            conn = connect()
            hits = topk_for_query(conn, corpus_id, query_vector, k=10)
            
            if hits:
                # Get chunk texts
                context_chunks = []
                for chunk_id, score in hits:
                    chunk_data = get_chunk_by_id(conn, chunk_id % 10_000)
                    if chunk_data:
                        context_chunks.append(chunk_data['text'])
                
                # Get graph context if concept hint provided
                graph_context = ""
                if concept_hint and st.session_state.neo4j_connected:
                    try:
                        neighbors = neighborhood(concept_hint, limit=10)
                        if neighbors:
                            graph_context = f"Graph context for '{concept_hint}': "
                            for record in neighbors:
                                if 'r' in record and 'm' in record:
                                    rel_type = record['r']['type']
                                    target = record['m']['name']
                                    graph_context += f"{concept_hint} {rel_type} {target}; "
                    except Exception:
                        pass
                
                # Generate answer
                with st.spinner("Generating answer..."):
                    answer = answer_question(question, context_chunks, graph_context)
                
                # Display answer
                st.subheader("Answer")
                st.write(answer)
                
                # Display sources
                st.subheader("Sources")
                for i, (chunk_id, score) in enumerate(hits[:5]):
                    chunk_data = get_chunk_by_id(conn, chunk_id % 10_000)
                    if chunk_data:
                        with st.expander(f"Source {i+1} (Score: {score:.3f})"):
                            st.write(f"**File:** {chunk_data['uri']}")
                            st.write(f"**Text:** {chunk_data['text'][:300]}{'...' if len(chunk_data['text']) > 300 else ''}")
            else:
                st.info("No relevant context found to answer the question")
            
            conn.close()
            
        except Exception as e:
            st.error(f"Q&A error: {e}")

# Footer
st.markdown("---")
st.markdown(
    "**GraphQnA** - Universal Knowledge-Graph Builder | "
    "Built with SQLite, Neo4j, OpenAI, and Streamlit"
)
