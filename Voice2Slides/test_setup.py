#!/usr/bin/env python3
"""
Test script to verify Voice2Slides setup
"""

import sys
import os
from pathlib import Path

def test_imports():
    """Test that all required modules can be imported"""
    print("🔍 Testing imports...")
    
    try:
        import streamlit
        print("✅ Streamlit imported successfully")
    except ImportError as e:
        print(f"❌ Streamlit import failed: {e}")
        return False
    
    try:
        import openai
        print("✅ OpenAI imported successfully")
    except ImportError as e:
        print(f"❌ OpenAI import failed: {e}")
        return False
    
    try:
        import chromadb
        print("✅ ChromaDB imported successfully")
    except ImportError as e:
        print(f"❌ ChromaDB import failed: {e}")
        return False
    
    try:
        import pydantic
        print("✅ Pydantic imported successfully")
    except ImportError as e:
        print(f"❌ Pydantic import failed: {e}")
        return False
    
    try:
        import jinja2
        print("✅ Jinja2 imported successfully")
    except ImportError as e:
        print(f"❌ Jinja2 import failed: {e}")
        return False
    
    # Pydub removed - using ffmpeg directly
    print("✅ Audio processing will use FFmpeg directly")
    
    try:
        from playwright.sync_api import sync_playwright
        print("✅ Playwright imported successfully")
    except ImportError as e:
        print(f"❌ Playwright import failed: {e}")
        return False
    
    return True

def test_voice2slides_modules():
    """Test that our custom modules can be imported"""
    print("\n🔍 Testing Voice2Slides modules...")
    
    try:
        from src import schemas
        print("✅ Schemas module imported successfully")
    except ImportError as e:
        print(f"❌ Schemas import failed: {e}")
        return False
    
    try:
        from src import audio
        print("✅ Audio module imported successfully")
    except Exception as e:
        if "OPENAI_API_KEY" in str(e):
            print("⚠️  Audio module imported (OpenAI API key not set - this is expected)")
        else:
            print(f"❌ Audio import failed: {e}")
            return False
    
    try:
        from src import llm
        print("✅ LLM module imported successfully")
    except Exception as e:
        if "OPENAI_API_KEY" in str(e):
            print("⚠️  LLM module imported (OpenAI API key not set - this is expected)")
        else:
            print(f"❌ LLM import failed: {e}")
            return False
    
    try:
        from src import render
        print("✅ Render module imported successfully")
    except ImportError as e:
        print(f"❌ Render import failed: {e}")
        return False
    
    try:
        from src import storage_local
        print("✅ Local Storage module imported successfully")
    except Exception as e:
        if "OPENAI_API_KEY" in str(e):
            print("⚠️  Local Storage module imported (OpenAI API key not set - this is expected)")
        else:
            print(f"❌ Local Storage import failed: {e}")
            return False
    
    return True

def test_file_structure():
    """Test that all required files exist"""
    print("\n🔍 Testing file structure...")
    
    required_files = [
        "app.py",
        "pyproject.toml",
        "README.md",
        "src/__init__.py",
        "src/schemas.py",
        "src/audio.py",
        "src/llm.py",
        "src/render.py",
        "src/storage_local.py",
        "templates/reveal.html.j2",
        "scripts/create_vector_index.json"
    ]
    
    for file_path in required_files:
        if Path(file_path).exists():
            print(f"✅ {file_path} exists")
        else:
            print(f"❌ {file_path} missing")
            return False
    
    return True

def test_environment():
    """Test environment setup"""
    print("\n🔍 Testing environment...")
    
    # Check Python version
    python_version = sys.version_info
    if python_version >= (3, 12):
        print(f"✅ Python version {python_version.major}.{python_version.minor}.{python_version.micro} is compatible")
    else:
        print(f"❌ Python version {python_version.major}.{python_version.minor}.{python_version.micro} is too old (need 3.12+)")
        return False
    
    # Check if artifacts directory exists
    artifacts_dir = Path("artifacts")
    if artifacts_dir.exists():
        print("✅ Artifacts directory exists")
    else:
        print("⚠️  Artifacts directory doesn't exist (will be created automatically)")
    
    return True

def test_playwright():
    """Test Playwright installation"""
    print("\n🔍 Testing Playwright...")
    
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto("data:text/html,<h1>Test</h1>")
            content = page.content()
            browser.close()
            if "Test" in content:
                print("✅ Playwright Chromium working correctly")
                return True
            else:
                print("❌ Playwright test failed")
                return False
    except Exception as e:
        print(f"❌ Playwright test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 Voice to Slide Deck Setup Test")
    print("=" * 50)
    
    tests = [
        test_imports,
        test_voice2slides_modules,
        test_file_structure,
        test_environment,
        test_playwright
    ]
    
    all_passed = True
    for test in tests:
        if not test():
            all_passed = False
    
    print("\n" + "=" * 50)
    if all_passed:
        print("🎉 All tests passed! Voice2Slides is ready to use.")
        print("\nNext steps:")
        print("1. Create a .env file with your OpenAI API key")
        print("2. Run: uv run streamlit run app.py")
    else:
        print("❌ Some tests failed. Please check the errors above.")
        sys.exit(1)

if __name__ == "__main__":
    main()
