# Quick Start Guide

## Installation

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Install FFmpeg:**
```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt-get install ffmpeg

# Windows
# Download from https://ffmpeg.org/download.html
```

## Running the Web Application

1. **Start the Flask server:**
```bash
python app.py
```

2. **Open your browser:**
```
http://localhost:8080
```

**Note:** The default port is 8080 to avoid conflicts with AirPlay Receiver on macOS. You can change it by setting the `PORT` environment variable:
```bash
PORT=5001 python app.py
```

3. **Use the application:**
   - **YouTube**: Paste a YouTube URL and click "Transcribe" (⚠️ Cookies required - see COOKIES_SETUP.md)
   - **File Upload**: Drag and drop an audio file or click to select, then click "Transcribe"

**Important:** YouTube downloads require cookies for authentication. Without cookies, YouTube will block all requests. See [COOKIES_SETUP.md](COOKIES_SETUP.md) for instructions on how to set up cookies.

## First Run

- The first time you run the application, it will download the Whisper Large V3 model (~3GB)
- This may take several minutes depending on your internet connection
- The model is cached locally for subsequent runs

## Tips

- For best results, select the language if you know it
- Long videos may take several minutes to download and transcribe
- GPU acceleration significantly speeds up transcription (if available)

## Troubleshooting

### Model Download Issues
- Ensure you have sufficient disk space (~3GB)
- Check your internet connection
- The model is downloaded from Hugging Face, so ensure you can access it

### YouTube Download Issues

#### 403 Forbidden Error
If you get a 403 Forbidden error:

1. **Update yt-dlp** (most common solution):
```bash
pip install --upgrade yt-dlp
```

2. **Check the video**: Make sure it's public and accessible in your region

3. **Try again**: YouTube may temporarily block requests

#### Other Issues
- Make sure you have a stable internet connection
- Some videos may be region-restricted or age-restricted
- Very long videos may take a long time to download

### Audio Format Issues
- Ensure FFmpeg is installed correctly
- The application supports most common audio formats (MP3, WAV, M4A, FLAC, etc.)

