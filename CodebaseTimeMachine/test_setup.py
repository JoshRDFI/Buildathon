#!/usr/bin/env python3
"""
Test script to verify Codebase Time Machine setup
"""

def test_imports():
    """Test that all modules can be imported"""
    try:
        import sys
        from pathlib import Path
        # Add src to path so we can import ctm modules
        sys.path.insert(0, str(Path(__file__).parent / "src"))
        
        from src import db, embeddings, vsearch, index_repo
        print("✅ All modules imported successfully")
        return True
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("   This is likely due to missing dependencies.")
        print("   Run: uv pip install -r requirements.txt")
        return False

def test_database():
    """Test database connection and initialization"""
    try:
        import sys
        from pathlib import Path
        # Add src to path so we can import ctm modules
        sys.path.insert(0, str(Path(__file__).parent / "src"))
        
        from src.db import connect, init_db
        conn = connect()
        init_db(conn)
        conn.close()
        print("✅ Database connection and initialization successful")
        return True
    except Exception as e:
        print(f"❌ Database error: {e}")
        return False

def main():
    print("🧪 Testing Codebase Time Machine Setup")
    print("=" * 40)
    
    success = True
    success &= test_imports()
    success &= test_database()
    
    print("=" * 40)
    if success:
        print("🎉 All tests passed! Setup is ready.")
        print("\nNext steps:")
        print("1. Create a .env file with your OPENAI_API_KEY")
        print("2. Run: python index_repo.py <repo_url>")
        print("3. Run: streamlit run app.py")
    else:
        print("❌ Some tests failed. Please check the errors above.")

if __name__ == "__main__":
    main()
