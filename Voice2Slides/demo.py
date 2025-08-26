#!/usr/bin/env python3
"""
Demo script for Voice2Slides
This script demonstrates the core functionality without requiring API keys
"""

import json
from pathlib import Path
from src.schemas import Deck, Slide
from src.render import render_deck_html, export_pdf_from_html

def create_demo_deck():
    """Create a sample deck to demonstrate the functionality"""
    
    # Create a sample deck
    demo_slides = [
        Slide(
            title="Introduction to Voice2Slides",
            bullets=[
                "Transform voice into polished slide decks",
                "AI-powered transcription and content generation",
                "Beautiful Reveal.js presentations",
                "Export to PDF and HTML formats"
            ],
            notes="Welcome everyone! Today we'll explore how Voice2Slides can revolutionize your presentation workflow by converting spoken content into professional slide decks."
        ),
        Slide(
            title="Key Features",
            bullets=[
                "🎤 Audio input (WAV, MP3, M4A, WEBM)",
                "🎯 OpenAI transcription with high accuracy",
                "🤖 AI-generated slide content and structure",
                "🎨 Multiple Reveal.js themes",
                "📄 PDF export with Playwright"
            ],
            notes="Voice2Slides offers a comprehensive solution for creating presentations from audio. The AI understands context and creates relevant, well-structured slides."
        ),
        Slide(
            title="Technical Architecture",
            bullets=[
                "Streamlit web interface",
                "OpenAI API integration",
                "MongoDB Atlas for storage",
                "Vector embeddings for search",
                "FFmpeg for audio processing"
            ],
            notes="The application is built with modern technologies, ensuring scalability and reliability. Vector search enables finding similar content across presentations."
        ),
        Slide(
            title="Workflow",
            bullets=[
                "1. Upload or record audio",
                "2. AI transcribes to text",
                "3. Review and edit transcript",
                "4. Generate slide deck",
                "5. Preview and export"
            ],
            notes="The workflow is designed to be intuitive and efficient. Users can review and edit the transcript before generating slides, ensuring quality control."
        ),
        Slide(
            title="Benefits",
            bullets=[
                "Save hours of manual work",
                "Consistent presentation quality",
                "Speaker notes included",
                "Professional formatting",
                "Easy sharing and collaboration"
            ],
            notes="Voice2Slides significantly reduces the time and effort required to create professional presentations while maintaining high quality standards."
        ),
        Slide(
            title="Get Started Today",
            bullets=[
                "Set up your OpenAI API key",
                "Install dependencies with uv",
                "Run the Streamlit application",
                "Upload your first audio file",
                "Experience the magic!"
            ],
            notes="Getting started is easy! Just follow the setup instructions in the README, and you'll be creating beautiful presentations from voice in no time."
        )
    ]
    
    deck = Deck(
        topic="Voice to Slide Deck Demo",
        slides=demo_slides
    )
    
    return deck

def main():
    """Run the demo"""
    print("🎙️ → 📑 Voice to Slide Deck Demo")
    print("=" * 50)
    
    # Create demo deck
    print("Creating demo deck...")
    deck = create_demo_deck()
    
    print(f"✅ Created deck: '{deck.topic}'")
    print(f"📊 Generated {len(deck.slides)} slides")
    
    # Show deck structure
    print("\n📋 Deck Structure:")
    for i, slide in enumerate(deck.slides, 1):
        print(f"  Slide {i}: {slide.title}")
        print(f"    Bullets: {len(slide.bullets)}")
        print(f"    Notes: {len(slide.notes)} characters")
    
    # Render HTML
    print("\n🎨 Rendering HTML...")
    try:
        html_path = render_deck_html(deck, theme="black")
        print(f"✅ HTML rendered: {html_path}")
        
        # Show file size
        file_size = html_path.stat().st_size / 1024  # KB
        print(f"📁 File size: {file_size:.1f} KB")
        
    except Exception as e:
        print(f"❌ HTML rendering failed: {e}")
        return
    
    # Try PDF export (if Playwright is available)
    print("\n📄 Testing PDF export...")
    try:
        pdf_path = export_pdf_from_html(html_path)
        print(f"✅ PDF exported: {pdf_path}")
        
        # Show file size
        file_size = pdf_path.stat().st_size / 1024  # KB
        print(f"📁 File size: {file_size:.1f} KB")
        
    except Exception as e:
        print(f"⚠️  PDF export failed: {e}")
        print("   (This is expected if Playwright/Chromium is not fully set up)")
    
    # Show speaker notes
    print("\n📝 Speaker Notes Preview:")
    for i, slide in enumerate(deck.slides, 1):
        print(f"\n--- Slide {i}: {slide.title} ---")
        print(slide.notes[:100] + "..." if len(slide.notes) > 100 else slide.notes)
    
    print("\n" + "=" * 50)
    print("🎉 Demo completed successfully!")
    print("\nTo run the full application:")
    print("1. Set up your OpenAI API key in .env")
    print("2. Run: uv run streamlit run app.py")
    print("3. Upload an audio file and see the magic!")

if __name__ == "__main__":
    main()
