#!/usr/bin/env python3
"""
Whisper Large V3 Audio Transcription Tool
Transcribes audio files or microphone input using OpenAI Whisper Large V3 model
"""

import argparse
import sys
from pathlib import Path
from typing import Optional

try:
    from transformers import pipeline
    import torch
    import librosa
    import numpy as np
except ImportError as e:
    print(f"Error: Missing required package. Please install dependencies: {e}")
    print("Run: pip install -r requirements.txt")
    sys.exit(1)


class WhisperTranscriber:
    """Transcriber using Whisper Small V3 model"""
    
    def __init__(self, device: Optional[str] = None, verbose: bool = True):
        """
        Initialize the transcriber with Whisper Large V3 model
        
        Args:
            device: Device to use ('cuda', 'cpu', or None for auto-detect)
            verbose: Whether to print progress messages
        """
        if device is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"
        
        self.device = device
        self.verbose = verbose
        
        if self.verbose:
            print(f"Loading Whisper Large V3 model on {device}...")
            print("This may take a few minutes on first run (downloading model)...")
        
        # Initialize the pipeline with Whisper Large V3
        # Let transformers handle dtype automatically (avoids deprecation warning)
        # Transformers will choose optimal dtype based on device:
        # - CPU: float32 (default)
        # - CUDA: optimized dtype automatically
        self.pipe = pipeline("automatic-speech-recognition", model="openai/whisper-small", device=0 if device == "cuda" else -1)

        
        if self.verbose:
            print("Model loaded successfully!")
    
    def transcribe_file(self, audio_path: str, language: Optional[str] = None) -> str:
        """
        Transcribe an audio file
        
        Args:
            audio_path: Path to the audio file
            language: Language code (e.g., 'en', 'ru', 'kk') or None for auto-detect
            
        Returns:
            Transcribed text
        """
        audio_path = Path(audio_path)
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")
        
        # Load audio file using librosa (handles various formats)
        if self.verbose:
            print(f"Loading audio file: {audio_path}")
            print("This may take a while for long audio files...")
        
        audio, sr = librosa.load(str(audio_path), sr=16000)
        
        duration = len(audio) / sr
        if self.verbose:
            print(f"Audio loaded: {duration:.2f} seconds ({duration/60:.2f} minutes)")
            print(f"Transcribing... (this may take {duration/10:.1f}-{duration/5:.1f} seconds on CPU)")
        
        # Prepare parameters for transcription
        generate_kwargs = {}
        if language:
            generate_kwargs["language"] = language
        
        # Transcribe
        # For long audio (>30 seconds), Whisper requires return_timestamps=True
        # We'll enable timestamps for all audio to handle long files properly
        if self.verbose:
            print("Processing audio with Whisper Large V3 model...")
        
        result = self.pipe(
            audio,
            generate_kwargs=generate_kwargs,
            return_timestamps=True,  # Required for audio > 30 seconds
        )
        
        if self.verbose:
            print("Transcription complete!")
        
        # Extract text from result
        # When return_timestamps=True, result can be:
        # - dict with "text" key (full text)
        # - list of chunks with timestamps (for chunked results)
        if isinstance(result, dict):
            text = result.get("text", "")
            if self.verbose and text:
                print(f"Extracted {len(text)} characters from dict result")
            return text
        elif isinstance(result, list):
            # Result is a list of chunks with timestamps
            # Each chunk is a dict with "text" and optionally "timestamp" keys
            text_parts = []
            for item in result:
                if isinstance(item, dict) and "text" in item:
                    text_parts.append(item["text"].strip())
            text = " ".join(text_parts).strip()
            if self.verbose:
                print(f"Extracted {len(text)} characters from {len(result)} chunks")
            return text
        else:
            # Fallback: try to convert to string
            if self.verbose:
                print(f"Warning: Unexpected result type: {type(result)}")
            return str(result) if result else ""
    
    def transcribe_microphone(self, duration: int = 10, language: Optional[str] = None) -> str:
        """
        Record audio from microphone and transcribe
        
        Args:
            duration: Recording duration in seconds
            language: Language code (e.g., 'en', 'ru', 'kk') or None for auto-detect
            
        Returns:
            Transcribed text
        """
        try:
            import sounddevice as sd
        except ImportError:
            raise ImportError(
                "sounddevice is required for microphone input. "
                "Install it with: pip install sounddevice"
            )
        
        print(f"Recording audio for {duration} seconds...")
        print("Speak now!")
        
        # Record audio
        sample_rate = 16000
        audio = sd.rec(
            int(duration * sample_rate),
            samplerate=sample_rate,
            channels=1,
            dtype=np.float32
        )
        sd.wait()  # Wait until recording is finished
        
        print("Recording finished. Transcribing...")
        
        # Convert to numpy array
        audio = audio.flatten()
        
        # Prepare parameters for transcription
        generate_kwargs = {}
        if language:
            generate_kwargs["language"] = language
        
        # Transcribe
        # Use return_timestamps=True for consistency (handles both short and long audio)
        result = self.pipe(
            audio,
            generate_kwargs=generate_kwargs,
            return_timestamps=True,
        )
        
        # Extract text from result (same handling as transcribe_file)
        if isinstance(result, dict):
            return result.get("text", "")
        elif isinstance(result, list):
            text_parts = []
            for item in result:
                if isinstance(item, dict) and "text" in item:
                    text_parts.append(item["text"].strip())
            return " ".join(text_parts).strip()
        else:
            return str(result) if result else ""


def main():
    """Main function for CLI interface"""
    parser = argparse.ArgumentParser(
        description="Transcribe audio using Whisper Large V3",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Transcribe an audio file
  python transcribe.py --file audio.mp3
  
  # Transcribe with specific language
  python transcribe.py --file audio.mp3 --language en
  
  # Record from microphone for 10 seconds
  python transcribe.py --mic --duration 10
  
  # Record from microphone with language
  python transcribe.py --mic --duration 15 --language ru
        """
    )
    
    parser.add_argument(
        "--file",
        type=str,
        help="Path to audio file to transcribe"
    )
    
    parser.add_argument(
        "--mic",
        action="store_true",
        help="Record audio from microphone"
    )
    
    parser.add_argument(
        "--duration",
        type=int,
        default=10,
        help="Recording duration in seconds (default: 10)"
    )
    
    parser.add_argument(
        "--language",
        type=str,
        default=None,
        help="Language code (e.g., 'en', 'ru', 'kk'). Auto-detect if not specified"
    )
    
    parser.add_argument(
        "--device",
        type=str,
        choices=["cuda", "cpu"],
        default=None,
        help="Device to use (cuda/cpu). Auto-detect if not specified"
    )
    
    parser.add_argument(
        "--output",
        type=str,
        help="Output file to save transcription (optional)"
    )
    
    args = parser.parse_args()
    
    # Validate arguments
    if not args.file and not args.mic:
        parser.error("Either --file or --mic must be specified")
    
    if args.file and args.mic:
        parser.error("Cannot use both --file and --mic at the same time")
    
    try:
        # Initialize transcriber
        transcriber = WhisperTranscriber(device=args.device)
        
        # Transcribe
        if args.file:
            text = transcriber.transcribe_file(args.file, language=args.language)
        else:
            text = transcriber.transcribe_microphone(
                duration=args.duration,
                language=args.language
            )
        
        # Output result
        print("\n" + "="*50)
        print("TRANSCRIPTION:")
        print("="*50)
        print(text)
        print("="*50)
        
        # Save to file if specified
        if args.output:
            output_path = Path(args.output)
            output_path.write_text(text, encoding="utf-8")
            print(f"\nTranscription saved to: {output_path}")
        
        return 0
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

