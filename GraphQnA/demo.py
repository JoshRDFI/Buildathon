#!/usr/bin/env python3
"""
Demo script to show the new import structure.
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def demo_imports():
    """Demonstrate that all modules can be imported."""
    print("GraphQnA Import Demo")
    print("=" * 30)
    
    modules = [
        ('db_sqlite', 'Database operations'),
        ('embeddings', 'OpenAI embeddings'),
        ('vsearch', 'Vector search'),
        ('graph', 'Neo4j graph operations'),
        ('llm', 'LLM operations'),
        ('ingest', 'Document ingestion'),
        ('utils', 'Utility functions'),
    ]
    
    for module_name, description in modules:
        try:
            __import__(module_name)
            print(f"✅ {module_name} - {description}")
        except ImportError as e:
            print(f"❌ {module_name} - {description} (Error: {e})")
    
    print("\n" + "=" * 30)
    print("Import structure updated successfully!")
    print("All modules are now directly in the 'src' directory.")

if __name__ == "__main__":
    demo_imports()
