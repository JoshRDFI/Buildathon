from openai import OpenAI
from pymongo import MongoClient
import os

# Initialize client lazily to avoid issues during import
_client = None

def get_client():
    global _client
    if _client is None:
        _client = OpenAI()
    return _client

class Store:
    def __init__(self, mongo_uri: str | None = None, db: str | None = None):
        mongo_uri = mongo_uri or os.getenv("MONGODB_URI")
        db = db or os.getenv("ATLAS_DB", "voice2slides")
        self.mc = MongoClient(mongo_uri)
        self.db = self.mc[db]
        self.decks = self.db[os.getenv("ATLAS_DECKS_COLLECTION", "decks")]
        self.slides = self.db[os.getenv("ATLAS_SLIDES_COLLECTION", "slides_vec")]

    def upsert_deck(self, deck_json: dict, transcript: str, project: str) -> str:
        """Save deck to MongoDB and create embeddings for each slide"""
        res = self.decks.insert_one({
            "project": project, 
            "transcript": transcript, 
            "deck": deck_json
        })
        deck_id = str(res.inserted_id)
        
        # Create embeddings for each slide
        model = os.getenv("OPENAI_EMBEDDINGS_MODEL", "text-embedding-3-small")
        for idx, s in enumerate(deck_json["slides"]):
            text = s["title"] + "\n" + "\n".join(s["bullets"]) + "\n" + s["notes"]
            emb = get_client().embeddings.create(
                model=model, 
                input=text
            ).data[0].embedding
            
            self.slides.insert_one({
                "deck_id": deck_id,
                "slide_index": idx,
                "text": text,
                "embedding": emb,
            })
        return deck_id
    
    def search_similar_slides(self, query: str, limit: int = 5):
        """Search for similar slides using vector search"""
        model = os.getenv("OPENAI_EMBEDDINGS_MODEL", "text-embedding-3-small")
        query_embedding = get_client().embeddings.create(
            model=model, 
            input=query
        ).data[0].embedding
        
        # Use MongoDB Atlas vector search
        pipeline = [
            {
                "$vectorSearch": {
                    "index": "default",
                    "path": "embedding",
                    "queryVector": query_embedding,
                    "numCandidates": limit * 10,
                    "limit": limit
                }
            },
            {
                "$project": {
                    "text": 1,
                    "deck_id": 1,
                    "slide_index": 1,
                    "score": {"$meta": "vectorSearchScore"}
                }
            }
        ]
        
        return list(self.slides.aggregate(pipeline))
