from openai import OpenAI
import io, tempfile, os, subprocess
from pathlib import Path

# Initialize client lazily to avoid issues during import
_client = None

def get_client():
    global _client
    if _client is None:
        _client = OpenAI()
    return _client

def normalize_audio_to_wav(file_bytes: bytes) -> io.BytesIO:
    """Normalize audio to 16kHz mono WAV for consistent ASR using FFmpeg"""
    with tempfile.NamedTemporaryFile(suffix=".tmp", delete=False) as input_tmp:
        input_tmp.write(file_bytes)
        input_path = input_tmp.name
    
    output_path = input_path + "_normalized.wav"
    
    try:
        # Use FFmpeg to convert to 16kHz mono WAV
        cmd = [
            "ffmpeg", "-y",  # Overwrite output file
            "-i", input_path,  # Input file
            "-ac", "1",  # Mono audio
            "-ar", "16000",  # 16kHz sample rate
            "-acodec", "pcm_s16le",  # 16-bit PCM
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise Exception(f"FFmpeg failed: {result.stderr}")
        
        # Read the normalized audio
        with open(output_path, "rb") as f:
            normalized_bytes = f.read()
        
        return io.BytesIO(normalized_bytes)
    
    finally:
        # Clean up temp files
        for path in [input_path, output_path]:
            if os.path.exists(path):
                os.unlink(path)

def transcribe_audio(file_bytes: bytes, model: str | None = None) -> str:
    """Transcribe audio using OpenAI's transcription API"""
    model = model or os.getenv("OPENAI_TRANSCRIBE_MODEL", "gpt-4o-transcribe")
    
    # Create a temporary WAV file
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        # If the input is already WAV, use it directly
        if file_bytes.startswith(b'RIFF'):
            tmp.write(file_bytes)
        else:
            # Normalize other formats to WAV
            wav_io = normalize_audio_to_wav(file_bytes)
            tmp.write(wav_io.read())
        
        tmp.flush()
        path = Path(tmp.name)
    
    try:
        with open(path, "rb") as f:
            resp = get_client().audio.transcriptions.create(model=model, file=f)
        return resp.text.strip()
    finally:
        # Clean up temp file
        if path.exists():
            path.unlink()
