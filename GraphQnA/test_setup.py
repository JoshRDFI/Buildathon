#!/usr/bin/env python3
"""
Test script to verify GraphQnA setup and basic functionality.
"""

import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_imports():
    """Test that all modules can be imported."""
    print("Testing imports...")
    
    try:
        from db_sqlite import connect, init_db
        print("✅ SQLite module imported successfully")
    except ImportError as e:
        print(f"❌ SQLite module import failed: {e}")
        return False
    
    try:
        from embeddings import client
        print("✅ Embeddings module imported successfully")
    except ImportError as e:
        print(f"❌ Embeddings module import failed: {e}")
        return False
    
    try:
        from vsearch import topk_for_query
        print("✅ Vector search module imported successfully")
    except ImportError as e:
        print(f"❌ Vector search module import failed: {e}")
        return False
    
    try:
        from graph import driver, test_connection
        print("✅ Graph module imported successfully")
    except ImportError as e:
        print(f"❌ Graph module import failed: {e}")
        return False
    
    try:
        from llm import extract_triples
        print("✅ LLM module imported successfully")
    except ImportError as e:
        print(f"❌ LLM module import failed: {e}")
        return False
    
    try:
        from ingest import ingest
        print("✅ Ingest module imported successfully")
    except ImportError as e:
        print(f"❌ Ingest module import failed: {e}")
        return False
    
    return True


def test_database():
    """Test database functionality."""
    print("\nTesting database...")
    
    try:
        from db_sqlite import connect, init_db, insert_doc, insert_chunks
        
        # Test connection
        conn = connect()
        init_db(conn)
        print("✅ Database connection and initialization successful")
        
        # Test document insertion
        doc_id = insert_doc(conn, {
            "corpus_id": "test",
            "uri": "test.txt",
            "title": "Test Document",
            "media_type": "text/plain",
            "bytes": 100
        })
        print(f"✅ Document insertion successful (ID: {doc_id})")
        
        # Test chunk insertion
        chunks = ["This is a test chunk.", "This is another test chunk."]
        insert_chunks(conn, doc_id, chunks)
        print("✅ Chunk insertion successful")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        return False


def test_environment():
    """Test environment variables."""
    print("\nTesting environment...")
    
    required_vars = ["OPENAI_API_KEY"]
    optional_vars = ["NEO4J_URI", "NEO4J_USER", "NEO4J_PASSWORD"]
    
    missing_required = []
    for var in required_vars:
        if not os.getenv(var):
            missing_required.append(var)
    
    if missing_required:
        print(f"❌ Missing required environment variables: {missing_required}")
        print("Please set these variables in your .env file")
        return False
    
    print("✅ Required environment variables are set")
    
    missing_optional = []
    for var in optional_vars:
        if not os.getenv(var):
            missing_optional.append(var)
    
    if missing_optional:
        print(f"⚠️  Missing optional environment variables: {missing_optional}")
        print("Neo4j features will not be available")
    else:
        print("✅ Optional environment variables are set")
    
    return True


def test_openai():
    """Test OpenAI API connection."""
    print("\nTesting OpenAI API...")
    
    try:
        from embeddings import embed_single
        
        # Test embedding generation
        test_text = "This is a test sentence."
        embedding = embed_single(test_text)
        
        if embedding and len(embedding) > 0:
            print(f"✅ OpenAI API connection successful (embedding dimension: {len(embedding)})")
            return True
        else:
            print("❌ OpenAI API returned empty embedding")
            return False
            
    except Exception as e:
        print(f"❌ OpenAI API test failed: {e}")
        return False


def test_neo4j():
    """Test Neo4j connection."""
    print("\nTesting Neo4j connection...")
    
    try:
        from graph import test_connection
        
        if test_connection():
            print("✅ Neo4j connection successful")
            return True
        else:
            print("❌ Neo4j connection failed")
            return False
            
    except Exception as e:
        print(f"❌ Neo4j test failed: {e}")
        return False


def test_sample_data():
    """Test with sample data."""
    print("\nTesting with sample data...")
    
    try:
        from ingest import ingest
        
        # Check if sample data exists
        sample_dir = Path(__file__).parent / "sample_data"
        if not sample_dir.exists():
            print("⚠️  Sample data directory not found")
            return True
        
        # Test ingestion
        result = ingest("test_corpus", txt_dir=str(sample_dir))
        print(f"✅ Sample data ingestion successful: {result}")
        return True
        
    except Exception as e:
        print(f"❌ Sample data test failed: {e}")
        return False


def main():
    """Run all tests."""
    print("GraphQnA Setup Test")
    print("=" * 50)
    
    tests = [
        ("Imports", test_imports),
        ("Environment", test_environment),
        ("Database", test_database),
        ("OpenAI API", test_openai),
        ("Neo4j", test_neo4j),
        ("Sample Data", test_sample_data),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 50)
    print("Test Summary:")
    
    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\n{passed}/{len(results)} tests passed")
    
    if passed == len(results):
        print("🎉 All tests passed! GraphQnA is ready to use.")
        print("\nNext steps:")
        print("1. Run: streamlit run app.py")
        print("2. Open your browser to the provided URL")
        print("3. Start ingesting documents and exploring your knowledge graph!")
    else:
        print("⚠️  Some tests failed. Please check the errors above.")
        print("\nCommon issues:")
        print("- Set up your .env file with required API keys")
        print("- Install missing dependencies: uv sync")
        print("- Start Neo4j database if using graph features")


if __name__ == "__main__":
    main()
