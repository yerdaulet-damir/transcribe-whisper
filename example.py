#!/usr/bin/env python3
"""
Simple example of using Whisper Large V3 for transcription
"""

from transcribe import WhisperTranscriber

def example_transcribe_file():
    """Example: Transcribe an audio file"""
    # Initialize transcriber
    transcriber = WhisperTranscriber()
    
    # Transcribe audio file
    audio_file = "your_audio_file.mp3"  # Replace with your audio file path
    text = transcriber.transcribe_file(audio_file)
    
    print("Transcription:")
    print(text)
    
    # Save to file
    with open("transcription.txt", "w", encoding="utf-8") as f:
        f.write(text)
    print("\nTranscription saved to transcription.txt")


def example_transcribe_microphone():
    """Example: Record from microphone and transcribe"""
    # Initialize transcriber
    transcriber = WhisperTranscriber()
    
    # Record and transcribe (10 seconds)
    text = transcriber.transcribe_microphone(duration=10)
    
    print("Transcription:")
    print(text)


if __name__ == "__main__":
    # Uncomment the example you want to run
    
    # Example 1: Transcribe audio file
    # example_transcribe_file()
    
    # Example 2: Record from microphone
    example_transcribe_microphone()

