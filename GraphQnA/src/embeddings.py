from __future__ import annotations

import os
from typing import List

from openai import OpenAI


def client() -> OpenAI:
    """Create an OpenAI client with API key from environment."""
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY environment variable is required")
    return OpenAI(api_key=api_key)


def embed(texts: List[str], model: str | None = None) -> List[List[float]]:
    """Generate embeddings for a list of texts."""
    model = model or os.environ.get("MODEL_EMBEDDINGS", "text-embedding-3-small")
    
    if not texts:
        return []
    
    try:
        resp = client().embeddings.create(model=model, input=texts)
        return [d.embedding for d in resp.data]
    except Exception as e:
        raise RuntimeError(f"Failed to generate embeddings: {e}")


def embed_single(text: str, model: str | None = None) -> List[float]:
    """Generate embedding for a single text."""
    embeddings = embed([text], model)
    return embeddings[0] if embeddings else []
