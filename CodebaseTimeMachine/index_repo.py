#!/usr/bin/env python3
"""
Standalone script to index a git repository for Codebase Time Machine
"""

import sys
import os
from pathlib import Path

# Add src to path so we can import ctm modules
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.index_repo import index_repo

def main():
    if len(sys.argv) < 2:
        print("Usage: python index_repo.py <repo_url> [repo_id]")
        print("\nExamples:")
        print("  python index_repo.py https://github.com/psf/requests.git")
        print("  python index_repo.py https://github.com/psf/requests.git requests")
        sys.exit(1)
    
    repo_url = sys.argv[1]
    repo_id = sys.argv[2] if len(sys.argv) > 2 else None
    
    print(f"🔄 Indexing repository: {repo_url}")
    if repo_id:
        print(f"   Repository ID: {repo_id}")
    
    try:
        index_repo(repo_url, repo_id)
        print("✅ Repository indexed successfully!")
        print(f"   Database: {os.getenv('DB_PATH', 'ctm.db')}")
        print("\nNext steps:")
        print("  1. Run: streamlit run app.py")
        print("  2. Open the web interface and select your repository")
    except Exception as e:
        print(f"❌ Error indexing repository: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
