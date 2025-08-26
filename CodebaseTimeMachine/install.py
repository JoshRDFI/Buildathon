#!/usr/bin/env python3
"""
Installation script for Codebase Time Machine
"""

import subprocess
import sys
import os
from pathlib import Path

def run_command(cmd, description):
    """Run a command and handle errors"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e}")
        if e.stdout:
            print(f"   stdout: {e.stdout}")
        if e.stderr:
            print(f"   stderr: {e.stderr}")
        return False

def main():
    print("🚀 Installing Codebase Time Machine")
    print("=" * 50)
    
    # Check if we're in a virtual environment or using uv
    if not hasattr(sys, 'real_prefix') and not (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
        print("⚠️  Warning: You're not in a virtual environment.")
        print("   Consider creating one with uv: uv venv")
        response = input("   Continue anyway? (y/N): ")
        if response.lower() != 'y':
            print("Installation cancelled.")
            return
    
    # Install dependencies
    success = True
    
    # Check if uv is available
    try:
        subprocess.run(["uv", "--version"], check=True, capture_output=True)
        print("✅ uv is available")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ uv is not installed or not available")
        print("   Please install uv: pip install uv")
        return False
    
    # Install dependencies with uv
    if run_command("uv pip install -r requirements.txt", "Installing dependencies with uv"):
        print("✅ Dependencies installed with uv")
    else:
        print("❌ uv installation failed")
        success = False
    
    # Create .env file if it doesn't exist
    env_file = Path(".env")
    if not env_file.exists():
        print("📝 Creating .env file template...")
        env_content = """# OpenAI API Configuration
OPENAI_API_KEY=sk-...replace-me...
MODEL_EMBEDDINGS=text-embedding-3-small
MODEL_CHAT=gpt-4o-mini

# Database Configuration
DB_PATH=ctm.db

# Optional: GitHub Integration
# GITHUB_TOKEN=ghp_...optional...

# Optional: Jira Integration
# JIRA_BASE_URL=https://your-domain.atlassian.net
# JIRA_TOKEN=...optional...
"""
        with open(env_file, 'w') as f:
            f.write(env_content)
        print("✅ .env file created")
        print("   ⚠️  Please edit .env and add your OpenAI API key")
    
    # Test the installation
    print("\n🧪 Testing installation...")
    if run_command("python test_setup.py", "Running setup tests"):
        print("✅ Installation test passed")
    else:
        print("❌ Installation test failed")
        success = False
    
    print("\n" + "=" * 50)
    if success:
        print("🎉 Installation completed successfully!")
        print("\nNext steps:")
        print("1. Edit .env file and add your OpenAI API key")
        print("2. Run: python index_repo.py <repo_url>")
        print("3. Run: streamlit run app.py")
    else:
        print("❌ Installation had some issues. Please check the errors above.")

if __name__ == "__main__":
    main()
