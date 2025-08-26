import sqlite3
import chromadb
import json
import os
from pathlib import Path
from openai import OpenAI
from typing import List, Dict, Any
import uuid
from datetime import datetime

# Initialize OpenAI client
_client = None

def get_client():
    global _client
    if _client is None:
        _client = OpenAI()
    return _client

class LocalStore:
    def __init__(self, db_path: str = "voice2slides.db", chroma_path: str = "chroma_db"):
        """Initialize local storage with SQLite and ChromaDB"""
        self.db_path = db_path
        self.chroma_path = chroma_path
        
        # Initialize SQLite database
        self._init_sqlite()
        
        # Initialize ChromaDB for vector storage
        self._init_chromadb()
    
    def _init_sqlite(self):
        """Initialize SQLite database with required tables"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Create decks table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS decks (
                    id TEXT PRIMARY KEY,
                    project TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    transcript TEXT NOT NULL,
                    deck_json TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create slides table for metadata
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS slides (
                    id TEXT PRIMARY KEY,
                    deck_id TEXT NOT NULL,
                    slide_index INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    bullets TEXT NOT NULL,
                    notes TEXT NOT NULL,
                    FOREIGN KEY (deck_id) REFERENCES decks (id)
                )
            ''')
            
            conn.commit()
    
    def _init_chromadb(self):
        """Initialize ChromaDB for vector storage"""
        try:
            # Create ChromaDB client
            self.chroma_client = chromadb.PersistentClient(path=self.chroma_path)
            
            # Get or create collection for slide embeddings
            self.slides_collection = self.chroma_client.get_or_create_collection(
                name="slides",
                metadata={"hnsw:space": "cosine"}
            )
        except Exception as e:
            print(f"Warning: ChromaDB initialization failed: {e}")
            self.chroma_client = None
            self.slides_collection = None
    
    def upsert_deck(self, deck_json: dict, transcript: str, project: str) -> str:
        """Save deck to local database and create embeddings"""
        deck_id = str(uuid.uuid4())
        
        # Save to SQLite
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Insert deck
            cursor.execute('''
                INSERT INTO decks (id, project, topic, transcript, deck_json)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                deck_id,
                project,
                deck_json["topic"],
                transcript,
                json.dumps(deck_json)
            ))
            
            # Insert slides
            for idx, slide in enumerate(deck_json["slides"]):
                slide_id = str(uuid.uuid4())
                cursor.execute('''
                    INSERT INTO slides (id, deck_id, slide_index, title, bullets, notes)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    slide_id,
                    deck_id,
                    idx,
                    slide["title"],
                    json.dumps(slide["bullets"]),
                    slide["notes"]
                ))
            
            conn.commit()
        
        # Create embeddings if ChromaDB is available
        if self.chroma_client and self.slides_collection:
            try:
                model = os.getenv("OPENAI_EMBEDDINGS_MODEL", "text-embedding-3-small")
                
                for idx, slide in enumerate(deck_json["slides"]):
                    # Create text for embedding
                    text = slide["title"] + "\n" + "\n".join(slide["bullets"]) + "\n" + slide["notes"]
                    
                    # Get embedding
                    embedding = get_client().embeddings.create(
                        model=model,
                        input=text
                    ).data[0].embedding
                    
                    # Add to ChromaDB
                    self.slides_collection.add(
                        embeddings=[embedding],
                        documents=[text],
                        metadatas=[{
                            "deck_id": deck_id,
                            "slide_index": idx,
                            "title": slide["title"],
                            "project": project
                        }],
                        ids=[f"{deck_id}_slide_{idx}"]
                    )
            except Exception as e:
                print(f"Warning: Failed to create embeddings: {e}")
        
        return deck_id
    
    def get_deck(self, deck_id: str) -> Dict[str, Any]:
        """Retrieve a deck by ID"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Get deck
            cursor.execute('SELECT * FROM decks WHERE id = ?', (deck_id,))
            deck_row = cursor.fetchone()
            
            if not deck_row:
                return None
            
            # Get slides
            cursor.execute('''
                SELECT slide_index, title, bullets, notes 
                FROM slides 
                WHERE deck_id = ? 
                ORDER BY slide_index
            ''', (deck_id,))
            slides_rows = cursor.fetchall()
            
            # Reconstruct deck
            deck_data = {
                "id": deck_row[0],
                "project": deck_row[1],
                "topic": deck_row[2],
                "transcript": deck_row[3],
                "deck_json": json.loads(deck_row[4]),
                "created_at": deck_row[5],
                "slides": []
            }
            
            for slide_row in slides_rows:
                deck_data["slides"].append({
                    "slide_index": slide_row[0],
                    "title": slide_row[1],
                    "bullets": json.loads(slide_row[2]),
                    "notes": slide_row[3]
                })
            
            return deck_data
    
    def list_decks(self, project: str = None) -> List[Dict[str, Any]]:
        """List all decks, optionally filtered by project"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            if project:
                cursor.execute('''
                    SELECT id, project, topic, created_at 
                    FROM decks 
                    WHERE project = ? 
                    ORDER BY created_at DESC
                ''', (project,))
            else:
                cursor.execute('''
                    SELECT id, project, topic, created_at 
                    FROM decks 
                    ORDER BY created_at DESC
                ''')
            
            rows = cursor.fetchall()
            
            return [
                {
                    "id": row[0],
                    "project": row[1],
                    "topic": row[2],
                    "created_at": row[3]
                }
                for row in rows
            ]
    
    def search_similar_slides(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Search for similar slides using vector search"""
        if not self.chroma_client or not self.slides_collection:
            return []
        
        try:
            model = os.getenv("OPENAI_EMBEDDINGS_MODEL", "text-embedding-3-small")
            
            # Get query embedding
            query_embedding = get_client().embeddings.create(
                model=model,
                input=query
            ).data[0].embedding
            
            # Search in ChromaDB
            results = self.slides_collection.query(
                query_embeddings=[query_embedding],
                n_results=limit
            )
            
            # Format results
            similar_slides = []
            for i in range(len(results["ids"][0])):
                similar_slides.append({
                    "id": results["ids"][0][i],
                    "text": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "distance": results["distances"][0][i] if "distances" in results else None
                })
            
            return similar_slides
            
        except Exception as e:
            print(f"Warning: Vector search failed: {e}")
            return []
    
    def delete_deck(self, deck_id: str) -> bool:
        """Delete a deck and its slides"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Delete slides first
                cursor.execute('DELETE FROM slides WHERE deck_id = ?', (deck_id,))
                
                # Delete deck
                cursor.execute('DELETE FROM decks WHERE id = ?', (deck_id,))
                
                conn.commit()
            
            # Remove from ChromaDB if available
            if self.chroma_client and self.slides_collection:
                try:
                    # Get all slide IDs for this deck
                    results = self.slides_collection.get(
                        where={"deck_id": deck_id}
                    )
                    if results["ids"]:
                        self.slides_collection.delete(ids=results["ids"])
                except Exception as e:
                    print(f"Warning: Failed to delete from ChromaDB: {e}")
            
            return True
            
        except Exception as e:
            print(f"Error deleting deck: {e}")
            return False
