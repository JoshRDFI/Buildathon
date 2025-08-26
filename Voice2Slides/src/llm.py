from openai import OpenAI
from .schemas import Deck
import os

# Initialize client lazily to avoid issues during import
_client = None

def get_client():
    global _client
    if _client is None:
        _client = OpenAI()
    return _client

SYSTEM = (
    "You turn transcripts into structured slide decks. Return ONLY JSON matching the Deck schema."
)

PROMPT = (
    "Create a conference-ready deck with at least 5 slides. Each slide: concise title, 3-6 bullets, speaker notes."
)

def plan_deck(transcript: str, model: str | None = None) -> Deck:
    """Generate a structured slide deck from a transcript using OpenAI"""
    model = model or os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": f"Transcript:\n{transcript}\n\n{PROMPT}\nOutput strict JSON with fields: topic, slides[] (title, bullets[], notes)."}
    ]
    resp = get_client().chat.completions.create(
        model=model, 
        messages=messages, 
        response_format={"type": "json_object"}
    )
    return Deck.model_validate_json(resp.choices[0].message.content)
