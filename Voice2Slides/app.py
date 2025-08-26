import streamlit as st
import os
from dotenv import load_dotenv
from pathlib import Path
from src.audio import transcribe_audio
from src.llm import plan_deck
from src.render import render_deck_html, export_pdf_from_html
from src.storage_local import LocalStore

# Load environment variables
load_dotenv()

# Initialize local storage
try:
    store = LocalStore()
    local_db_connected = True
except Exception as e:
    st.warning(f"Local database connection failed: {e}")
    store = None
    local_db_connected = False

# Page configuration
st.set_page_config(
    page_title="Voice to Slide Deck", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for styling
st.markdown("""
<style>
    /* Main container styling */
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    
    /* Header styling */
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 15px;
        margin-bottom: 2rem;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    }
    
    .main-header h1 {
        color: white;
        font-size: 3rem;
        font-weight: bold;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    
    .main-header p {
        color: rgba(255,255,255,0.9);
        text-align: center;
        font-size: 1.2rem;
        margin: 0;
    }
    
    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    
    .stTabs [data-baseweb="tab"] {
        background-color: #f0f2f6;
        border-radius: 10px 10px 0 0;
        padding: 10px 20px;
        font-weight: 600;
    }
    
    .stTabs [aria-selected="true"] {
        background-color: #667eea;
        color: white;
    }
    
    /* Card styling */
    .stExpander {
        border: 1px solid #e0e0e0;
        border-radius: 10px;
        margin-bottom: 1rem;
    }
    
    /* Button styling */
    .stButton > button {
        border-radius: 10px;
        font-weight: 600;
        padding: 0.5rem 1.5rem;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }
    
    /* File uploader styling */
    .stFileUploader {
        border: 2px dashed #667eea;
        border-radius: 15px;
        padding: 2rem;
        text-align: center;
        background-color: #f8f9ff;
    }
    
    /* Sidebar styling */
    .css-1d391kg {
        background-color: #f8f9ff;
    }
    
    /* Success/Error message styling */
    .stAlert {
        border-radius: 10px;
        border: none;
    }
    
    /* Progress bar styling */
    .stProgress > div > div {
        background-color: #667eea;
    }
    
    /* Footer styling */
    .footer {
        background: linear-gradient(90deg, #f8f9ff 0%, #e8eaff 100%);
        padding: 1.5rem;
        border-radius: 15px;
        margin-top: 3rem;
        text-align: center;
        border: 1px solid #e0e0e0;
    }
    
    /* Feature highlights */
    .feature-highlight {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1rem;
        border-radius: 10px;
        margin: 1rem 0;
        text-align: center;
    }
    
    /* Stats cards */
    .stats-card {
        background: white;
        padding: 1.5rem;
        border-radius: 15px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        border: 1px solid #e0e0e0;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

# Main header with gradient background
st.markdown("""
<div class="main-header">
    <h1>🎙️ → 📑 Voice to Slide Deck</h1>
    <p>Transform your audio into polished slide decks with AI</p>
</div>
""", unsafe_allow_html=True)

# Feature highlights
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.markdown("""
    <div class="stats-card">
        <h3>🎤</h3>
        <h4>Audio Input</h4>
        <p>Upload WAV, MP3, M4A, WEBM</p>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="stats-card">
        <h3>🤖</h3>
        <h4>AI Processing</h4>
        <p>GPT-4o transcription & generation</p>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="stats-card">
        <h3>🎨</h3>
        <h4>Beautiful Slides</h4>
        <p>Reveal.js with multiple themes</p>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown("""
    <div class="stats-card">
        <h3>📄</h3>
        <h4>Export Options</h4>
        <p>PDF, HTML & speaker notes</p>
    </div>
    """, unsafe_allow_html=True)

# Sidebar configuration
with st.sidebar:
    st.markdown("""
    <div style="text-align: center; padding: 1rem; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 10px; margin-bottom: 2rem;">
        <h3 style="color: white; margin: 0;">⚙️ Settings</h3>
    </div>
    """, unsafe_allow_html=True)
    
    theme = st.selectbox(
        "🎨 Presentation Theme", 
        ["black", "white", "league", "moon", "night", "serif", "simple", "solarized"], 
        index=0,
        help="Choose the visual theme for your slides"
    )
    
    project = st.text_input(
        "📁 Project Name", 
        value="default",
        help="Name for organizing your decks"
    )
    
    st.markdown("---")
    
    # Status indicator
    if local_db_connected:
        st.markdown("""
        <div style="background: #d4edda; color: #155724; padding: 1rem; border-radius: 10px; border: 1px solid #c3e6cb;">
            <h4 style="margin: 0; color: #155724;">✅ Local Database Connected</h4>
            <p style="margin: 0.5rem 0 0 0; font-size: 0.9rem;">Your decks will be saved locally</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="background: #f8d7da; color: #721c24; padding: 1rem; border-radius: 10px; border: 1px solid #f5c6cb;">
            <h4 style="margin: 0; color: #721c24;">❌ Local Database Not Connected</h4>
            <p style="margin: 0.5rem 0 0 0; font-size: 0.9rem;">PDF export will still work, but decks won't be saved</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Quick stats
    st.markdown("""
    <div style="background: #e3f2fd; padding: 1rem; border-radius: 10px; border: 1px solid #bbdefb;">
        <h4 style="margin: 0; color: #1976d2;">📊 Quick Stats</h4>
        <p style="margin: 0.5rem 0 0 0; font-size: 0.9rem; color: #1976d2;">
            • Supported formats: WAV, MP3, M4A, WEBM<br>
            • AI models: GPT-4o Transcribe & Mini<br>
            • Export formats: PDF, HTML, Markdown
        </p>
    </div>
    """, unsafe_allow_html=True)

# Main content area with tabs
st.markdown("""
<div style="margin: 2rem 0;">
    <h2 style="text-align: center; color: #333; margin-bottom: 1rem;">🚀 Workflow</h2>
    <p style="text-align: center; color: #666; margin-bottom: 2rem;">Follow these steps to create your presentation</p>
</div>
""", unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs(["🎤 Audio Input", "📝 Transcript", "🎯 Generate Deck", "📊 Preview & Export"])

with tab1:
    st.markdown("""
    <div style="text-align: center; margin-bottom: 2rem;">
        <h2 style="color: #333;">🎤 Step 1: Upload Audio</h2>
        <p style="color: #666; font-size: 1.1rem;">Upload your audio file to get started</p>
    </div>
    """, unsafe_allow_html=True)
    
    # File upload area with enhanced styling
    st.markdown("""
    <div style="background: #f8f9ff; padding: 2rem; border-radius: 15px; border: 2px dashed #667eea; text-align: center; margin-bottom: 2rem;">
        <h3 style="color: #667eea; margin-bottom: 1rem;">📁 Audio File Upload</h3>
        <p style="color: #666; margin-bottom: 1rem;">Supported formats: WAV, MP3, M4A, WEBM</p>
        <p style="color: #999; font-size: 0.9rem;">Recommended: ~3 minutes or less for best results</p>
    </div>
    """, unsafe_allow_html=True)
    
    uploaded_file = st.file_uploader(
        "Choose an audio file",
        type=["wav", "mp3", "m4a", "webm"],
        help="Supported formats: WAV, MP3, M4A, WEBM (max ~3 minutes recommended)"
    )
    
    # Handle uploaded file
    if uploaded_file is not None:
        # Show file info
        file_size = len(uploaded_file.getvalue()) / (1024 * 1024)  # MB
        st.info(f"📁 File: {uploaded_file.name} ({file_size:.1f} MB)")
        
        # Transcribe button
        if st.button("🎯 Transcribe Audio", type="primary"):
            with st.spinner("🎵 Transcribing audio..."):
                try:
                    transcript = transcribe_audio(uploaded_file.getvalue())
                    st.session_state["transcript"] = transcript
                    st.success("✅ Transcription completed!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Transcription failed: {e}")

with tab2:
    st.header("2. Review Transcript")
    
    if "transcript" in st.session_state:
        transcript = st.session_state["transcript"]
        
        # Editable transcript
        edited_transcript = st.text_area(
            "Edit transcript if needed:",
            value=transcript,
            height=300,
            help="Review and edit the transcript before generating slides"
        )
        
        # Update transcript if edited
        if edited_transcript != transcript:
            st.session_state["transcript"] = edited_transcript
        
        # Generate deck button
        if st.button("🎯 Generate Slide Deck", type="primary"):
            with st.spinner("🤖 Generating slide deck..."):
                try:
                    deck = plan_deck(edited_transcript)
                    st.session_state["deck"] = deck
                    st.session_state["deck_json"] = deck.model_dump()
                    st.success("✅ Slide deck generated!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Deck generation failed: {e}")
    else:
        st.info("👆 Please upload and transcribe audio in the first tab")

with tab3:
    st.header("3. Generated Deck")
    
    if "deck" in st.session_state:
        deck = st.session_state["deck"]
        
        # Show deck overview
        st.subheader(f"📋 Topic: {deck.topic}")
        st.info(f"📊 {len(deck.slides)} slides generated")
        
        # Display slides
        for i, slide in enumerate(deck.slides, 1):
            with st.expander(f"Slide {i}: {slide.title}", expanded=i==1):
                st.markdown(f"**Title:** {slide.title}")
                st.markdown("**Bullet Points:**")
                for j, bullet in enumerate(slide.bullets, 1):
                    st.markdown(f"{j}. {bullet}")
                st.markdown("**Speaker Notes:**")
                st.text(slide.notes)
        
        # Render HTML
        if st.button("🎨 Render HTML", type="primary"):
            with st.spinner("🎨 Rendering HTML..."):
                try:
                    html_path = render_deck_html(deck, theme=theme)
                    st.session_state["html_path"] = str(html_path)
                    st.success("✅ HTML rendered!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ HTML rendering failed: {e}")
    else:
        st.info("👆 Please generate a deck in the previous tab")

with tab4:
    st.header("4. Preview & Export")
    
    if "html_path" in st.session_state:
        html_path = Path(st.session_state["html_path"])
        
        # Preview the slides
        st.subheader("📊 Slide Preview")
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        
        st.components.v1.html(
            html_content, 
            height=600, 
            scrolling=True
        )
        
        # Export options
        st.subheader("📤 Export Options")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            # PDF Export
            if st.button("📄 Export PDF", type="primary"):
                with st.spinner("📄 Generating PDF..."):
                    try:
                        pdf_path = export_pdf_from_html(html_path)
                        with open(pdf_path, "rb") as f:
                            st.download_button(
                                "💾 Download PDF",
                                data=f.read(),
                                file_name=f"{deck.topic.replace(' ', '_')}_deck.pdf",
                                mime="application/pdf"
                            )
                    except Exception as e:
                        st.error(f"❌ PDF export failed: {e}")
        
        with col2:
            # HTML Download
            with open(html_path, "r", encoding="utf-8") as f:
                html_content = f.read()
            st.download_button(
                "🌐 Download HTML",
                data=html_content,
                file_name=f"{deck.topic.replace(' ', '_')}_deck.html",
                mime="text/html"
            )
        
        with col3:
            # Save to Local Database
            if local_db_connected and st.button("💾 Save to Database"):
                with st.spinner("💾 Saving to database..."):
                    try:
                        deck_id = store.upsert_deck(
                            st.session_state["deck_json"],
                            st.session_state["transcript"],
                            project
                        )
                        st.success(f"✅ Saved! Deck ID: {deck_id}")
                    except Exception as e:
                        st.error(f"❌ Save failed: {e}")
        
        # Speaker Notes
        if "deck" in st.session_state:
            st.subheader("📝 Speaker Notes")
            notes_content = ""
            for i, slide in enumerate(st.session_state["deck"].slides, 1):
                notes_content += f"## Slide {i}: {slide.title}\n\n"
                notes_content += f"{slide.notes}\n\n"
                notes_content += "---\n\n"
            
            st.download_button(
                "📝 Download Speaker Notes",
                data=notes_content,
                file_name=f"{deck.topic.replace(' ', '_')}_speaker_notes.md",
                mime="text/markdown"
            )
            
            # Show notes in expandable section
            with st.expander("📝 View Speaker Notes"):
                st.markdown(notes_content)
    
    else:
        st.info("👆 Please render HTML in the previous tab")

# Footer
st.markdown("""
<div class="footer">
    <h4>🎉 Voice to Slide Deck</h4>
    <p>Transform voice to slides with AI | Built with Streamlit, OpenAI, and Reveal.js</p>
    <p style="font-size: 0.9rem; color: #666; margin-top: 1rem;">
        ✨ Powered by GPT-4o | 🎨 Beautiful Presentations | 📊 Local Storage
    </p>
</div>
""", unsafe_allow_html=True)
