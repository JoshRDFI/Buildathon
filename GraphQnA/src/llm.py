from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

from openai import OpenAI


def client() -> OpenAI:
    """Create an OpenAI client with API key from environment."""
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY environment variable is required")
    return OpenAI(api_key=api_key)


def extract_triples(text: str, model: str | None = None) -> List[Dict[str, Any]]:
    """Extract triples (subject, predicate, object) from text using LLM."""
    model = model or os.environ.get("MODEL_CHAT", "gpt-3.5-turbo")
    
    prompt = f"""
    Extract knowledge triples from the following text. 
    Each triple should be in the format: (subject, predicate, object)
    
    Focus on:
    - Entities and their relationships
    - Concepts and their properties
    - Actions and their targets
    - Definitions and explanations
    
    Text: {text}
    
    Return only valid JSON array of objects with keys: s_id, s, p, o_id, o, confidence
    Example: [{{"s_id": "concept:auth", "s": "authentication", "p": "relates_to", "o_id": "concept:oauth2", "o": "OAuth 2.0", "confidence": 0.9}}]
    """
    
    try:
        response = client().chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=1000,
        )
        
        content = response.choices[0].message.content
        if not content:
            return []
        
        # Try to parse JSON from the response
        try:
            triples = json.loads(content)
            if isinstance(triples, list):
                return triples
        except json.JSONDecodeError:
            # Fallback: try to extract JSON from the response
            import re
            json_match = re.search(r'\[.*\]', content, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group())
                except json.JSONDecodeError:
                    pass
        
        return []
        
    except Exception as e:
        print(f"Error extracting triples: {e}")
        return []


def answer_question(
    question: str,
    context_chunks: List[str],
    graph_context: str = "",
    model: str | None = None,
) -> str:
    """Generate an answer to a question using context chunks and graph information."""
    model = model or os.environ.get("MODEL_CHAT", "gpt-3.5-turbo")
    
    context_text = "\n\n".join([f"Context {i+1}: {chunk}" for i, chunk in enumerate(context_chunks)])
    
    prompt = f"""
    Answer the following question based on the provided context and knowledge graph information.
    
    Question: {question}
    
    Context from documents:
    {context_text}
    
    Knowledge graph context:
    {graph_context}
    
    Instructions:
    1. Answer the question based on the provided context
    2. If the answer is not in the context, say so
    3. Include relevant citations from the context
    4. Be concise but comprehensive
    5. Use the knowledge graph information to provide additional insights
    
    Answer:
    """
    
    try:
        response = client().chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=1000,
        )
        
        return response.choices[0].message.content or "No answer generated."
        
    except Exception as e:
        return f"Error generating answer: {e}"


def summarize_text(text: str, model: str | None = None) -> str:
    """Generate a summary of the given text."""
    model = model or os.environ.get("MODEL_CHAT", "gpt-3.5-turbo")
    
    prompt = f"""
    Provide a concise summary of the following text, focusing on the main concepts and key information:
    
    {text}
    
    Summary:
    """
    
    try:
        response = client().chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=300,
        )
        
        return response.choices[0].message.content or "No summary generated."
        
    except Exception as e:
        return f"Error generating summary: {e}"


def extract_key_concepts(text: str, model: str | None = None) -> List[str]:
    """Extract key concepts from text."""
    model = model or os.environ.get("MODEL_CHAT", "gpt-3.5-turbo")
    
    prompt = f"""
    Extract the key concepts and entities from the following text. 
    Return only a JSON array of concept names as strings.
    
    Text: {text}
    
    Example: ["authentication", "OAuth 2.0", "security", "API"]
    """
    
    try:
        response = client().chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=200,
        )
        
        content = response.choices[0].message.content
        if not content:
            return []
        
        try:
            concepts = json.loads(content)
            if isinstance(concepts, list):
                return [str(c) for c in concepts if c]
        except json.JSONDecodeError:
            pass
        
        return []
        
    except Exception as e:
        print(f"Error extracting concepts: {e}")
        return []
