from __future__ import annotations

import glob
import hashlib
import os
from pathlib import Path
from typing import List, Optional

import httpx
from bs4 import BeautifulSoup

from db_sqlite import connect, init_db, insert_doc, insert_chunks, upsert_vector
from embeddings import embed
from graph import add_document_node, link_concept_to_document, upsert_triples
from llm import extract_key_concepts, extract_triples

CHUNK_SIZE = 700
CHUNK_OVERLAP = 120
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB limit per file


def _split_text(text: str) -> List[str]:
    """Split text into overlapping chunks."""
    text = text.strip()
    if not text:
        return []
    
    chunks = []
    i = 0
    while i < len(text):
        chunk = text[i : i + CHUNK_SIZE]
        chunks.append(chunk)
        i += CHUNK_SIZE - CHUNK_OVERLAP
        if i >= len(text):
            break
    
    return chunks


def _fetch_url(url: str) -> Optional[str]:
    """Fetch and clean content from a URL."""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        response = httpx.get(url, timeout=30.0, follow_redirects=True, headers=headers)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, "html.parser")
        
        # Remove unwanted elements
        for tag in soup(["script", "style", "noscript", "nav", "footer", "header"]):
            tag.decompose()
        
        # Extract text
        text = soup.get_text(separator=" ", strip=True)
        
        # Basic cleaning
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        text = " ".join(lines)
        
        return text if len(text) > 100 else None  # Minimum content threshold
        
    except Exception as e:
        print(f"Error fetching {url}: {e}")
        return None


def _get_file_hash(filepath: str) -> str:
    """Generate a hash for file content to detect duplicates."""
    with open(filepath, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def _process_text_file(filepath: str, corpus_id: str) -> Optional[int]:
    """Process a single text file."""
    try:
        # Check file size
        file_size = os.path.getsize(filepath)
        if file_size > MAX_FILE_SIZE:
            print(f"Skipping large file: {filepath} ({file_size} bytes)")
            return None
        
        # Determine media type based on file extension
        file_ext = os.path.splitext(filepath)[1].lower()
        media_type_map = {
            '.txt': 'text/plain',
            '.md': 'text/markdown',
            '.rst': 'text/x-rst',
            '.py': 'text/x-python',
            '.js': 'text/javascript',
            '.html': 'text/html',
            '.css': 'text/css',
            '.json': 'application/json',
            '.xml': 'application/xml',
            '.csv': 'text/csv',
        }
        media_type = media_type_map.get(file_ext, 'text/plain')
        
        # Read file content
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        
        if not text.strip():
            return None
        
        # Split into chunks
        chunks = _split_text(text)
        if not chunks:
            return None
        
        # Insert into database
        conn = connect()
        doc_id = insert_doc(
            conn,
            {
                "corpus_id": corpus_id,
                "uri": filepath,
                "title": os.path.basename(filepath),
                "media_type": media_type,
                "bytes": len(text.encode("utf-8")),
            },
        )
        
        insert_chunks(conn, doc_id, chunks)
        
        # Generate embeddings
        embeddings = embed(chunks)
        for i, embedding in enumerate(embeddings):
            upsert_vector(
                conn, doc_id * 10_000 + i, corpus_id, "chunk", embedding
            )
        
        # Extract triples and add to graph
        all_triples = []
        for i, chunk in enumerate(chunks):
            triples = extract_triples(chunk)
            for triple in triples:
                triple["doc_id"] = doc_id
                triple["chunk_id"] = i
                all_triples.append(triple)
        
        if all_triples:
            upsert_triples(all_triples)
        
        # Add document node to graph
        add_document_node(str(doc_id), filepath, os.path.basename(filepath))
        
        conn.commit()
        conn.close()
        
        return doc_id
        
    except Exception as e:
        print(f"Error processing file {filepath}: {e}")
        return None


def _process_url(url: str, corpus_id: str) -> Optional[int]:
    """Process a single URL."""
    try:
        text = _fetch_url(url)
        if not text:
            return None
        
        # Split into chunks
        chunks = _split_text(text)
        if not chunks:
            return None
        
        # Insert into database
        conn = connect()
        doc_id = insert_doc(
            conn,
            {
                "corpus_id": corpus_id,
                "uri": url,
                "title": url,
                "media_type": "text/html",
                "bytes": len(text.encode("utf-8")),
            },
        )
        
        insert_chunks(conn, doc_id, chunks)
        
        # Generate embeddings
        embeddings = embed(chunks)
        for i, embedding in enumerate(embeddings):
            upsert_vector(
                conn, doc_id * 10_000 + i, corpus_id, "chunk", embedding
            )
        
        # Extract triples and add to graph
        all_triples = []
        for i, chunk in enumerate(chunks):
            triples = extract_triples(chunk)
            for triple in triples:
                triple["doc_id"] = doc_id
                triple["chunk_id"] = i
                all_triples.append(triple)
        
        if all_triples:
            upsert_triples(all_triples)
        
        # Add document node to graph
        add_document_node(str(doc_id), url, url)
        
        conn.commit()
        conn.close()
        
        return doc_id
        
    except Exception as e:
        print(f"Error processing URL {url}: {e}")
        return None


def ingest(
    corpus_id: str,
    txt_dir: Optional[str] = None,
    urls: Optional[List[str]] = None,
    extract_graph: bool = True,
) -> dict:
    """Main ingestion function."""
    conn = connect()
    init_db(conn)
    conn.close()
    
    processed_files = 0
    processed_urls = 0
    total_chunks = 0
    
    # Process text files
    if txt_dir and os.path.isdir(txt_dir):
        # Support multiple file types for repository processing
        supported_extensions = ['.txt', '.md', '.rst', '.py', '.js', '.html', '.css', '.json', '.xml', '.csv']
        txt_files = []
        for ext in supported_extensions:
            txt_files.extend(glob.glob(os.path.join(txt_dir, "**", f"*{ext}"), recursive=True))
        
        # Filter out common directories to skip (like .git, node_modules, etc.)
        filtered_files = []
        skip_dirs = {'.git', 'node_modules', '__pycache__', '.pytest_cache', 'venv', 'env', '.venv'}
        for filepath in txt_files:
            path_parts = Path(filepath).parts
            if not any(skip_dir in path_parts for skip_dir in skip_dirs):
                filtered_files.append(filepath)
        
        print(f"Found {len(filtered_files)} text files (filtered from {len(txt_files)} total)")
        
        for filepath in sorted(filtered_files):
            doc_id = _process_text_file(filepath, corpus_id)
            if doc_id:
                processed_files += 1
                # Count chunks for this document
                conn = connect()
                chunks = conn.execute(
                    "SELECT COUNT(*) FROM chunks WHERE doc_id = ?", (doc_id,)
                ).fetchone()[0]
                total_chunks += chunks
                conn.close()
    
    # Process URLs
    if urls:
        print(f"Processing {len(urls)} URLs")
        for url in urls:
            doc_id = _process_url(url, corpus_id)
            if doc_id:
                processed_urls += 1
                # Count chunks for this document
                conn = connect()
                chunks = conn.execute(
                    "SELECT COUNT(*) FROM chunks WHERE doc_id = ?", (doc_id,)
                ).fetchone()[0]
                total_chunks += chunks
                conn.close()
    
    return {
        "corpus_id": corpus_id,
        "processed_files": processed_files,
        "processed_urls": processed_urls,
        "total_chunks": total_chunks,
    }


if __name__ == "__main__":
    import sys
    
    corpus_id = sys.argv[1] if len(sys.argv) > 1 else "corpus1"
    txt_dir = sys.argv[2] if len(sys.argv) > 2 else None
    urls = sys.argv[3:] if len(sys.argv) > 3 else []
    
    result = ingest(corpus_id, txt_dir, urls)
    print(f"Ingestion complete: {result}")
