from __future__ import annotations
import os, math
from typing import List
from openai import OpenAI

def cosine(a: List[float], b: List[float]) -> float:
    num = sum(x*y for x,y in zip(a,b))
    da = math.sqrt(sum(x*x for x in a)); db = math.sqrt(sum(y*y for y in b))
    return 0.0 if da == 0 or db == 0 else num/(da*db)

def get_client() -> OpenAI:
    return OpenAI(api_key=os.environ.get('OPENAI_API_KEY'))

def embed_chunks(chunks: list[str], model: str | None = None) -> list[list[float]]:
    model = model or os.environ.get('MODEL_EMBEDDINGS', 'text-embedding-3-small')
    client = get_client()
    resp = client.embeddings.create(model=model, input=chunks)
    return [d.embedding for d in resp.data]
