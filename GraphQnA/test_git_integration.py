#!/usr/bin/env python3
"""
Test script to verify Git repository integration.
"""

import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_git_clone():
    """Test Git cloning functionality."""
    print("Testing Git repository integration...")
    
    try:
        import subprocess
        import tempfile
        
        # Test with a small public repository
        test_repo = "https://github.com/octocat/Hello-World.git"
        
        with tempfile.TemporaryDirectory() as temp_dir:
            print(f"Cloning test repository to {temp_dir}...")
            
            # Clone the repository
            clone_cmd = ["git", "clone", "--depth", "1", test_repo, temp_dir]
            result = subprocess.run(clone_cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                print("✅ Git clone successful")
                
                # Check if files were cloned
                files = list(Path(temp_dir).rglob("*"))
                print(f"Found {len(files)} files in repository")
                
                # Check for text files
                text_files = []
                for ext in ['.txt', '.md', '.py', '.js', '.html']:
                    text_files.extend(Path(temp_dir).rglob(f"*{ext}"))
                
                print(f"Found {len(text_files)} text files")
                
                if text_files:
                    print("✅ Repository contains text files for processing")
                    return True
                else:
                    print("⚠️  No text files found in test repository")
                    return True  # Still successful, just no text files
            else:
                print(f"❌ Git clone failed: {result.stderr}")
                return False
                
    except Exception as e:
        print(f"❌ Git integration test failed: {e}")
        return False

def test_ingest_with_git():
    """Test ingestion with Git repository."""
    print("\nTesting ingestion with Git repository...")
    
    try:
        from ingest import ingest
        
        # Test with a small repository
        test_repo = "https://github.com/octocat/Hello-World.git"
        
        import subprocess
        import tempfile
        
        with tempfile.TemporaryDirectory() as temp_dir:
            # Clone repository
            clone_cmd = ["git", "clone", "--depth", "1", test_repo, temp_dir]
            result = subprocess.run(clone_cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                # Test ingestion
                result = ingest("test_git_corpus", txt_dir=temp_dir)
                print(f"✅ Ingestion result: {result}")
                return True
            else:
                print(f"❌ Failed to clone repository for ingestion test")
                return False
                
    except Exception as e:
        print(f"❌ Ingestion test failed: {e}")
        return False

def main():
    """Run Git integration tests."""
    print("GraphQnA Git Integration Test")
    print("=" * 40)
    
    tests = [
        ("Git Clone", test_git_clone),
        ("Git Ingestion", test_ingest_with_git),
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
    print("\n" + "=" * 40)
    print("Test Summary:")
    
    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\n{passed}/{len(results)} tests passed")
    
    if passed == len(results):
        print("🎉 Git integration is working!")
        print("\nYou can now use Git repositories in the Streamlit app:")
        print("1. Run: streamlit run app.py")
        print("2. Go to the Ingest tab")
        print("3. Enter a Git repository URL")
        print("4. Select file types and click 'Clone and Process Repository'")
    else:
        print("⚠️  Some Git tests failed.")
        print("Make sure Git is installed and accessible.")

if __name__ == "__main__":
    main()
