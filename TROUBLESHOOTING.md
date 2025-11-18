# Troubleshooting Guide

## YouTube 403 Forbidden Error

### Problem
When trying to download a YouTube video, you get an error:
```
ERROR: unable to download video data: HTTP Error 403: Forbidden
```

### Solution

#### 1. Update yt-dlp (Most Common Fix)
YouTube frequently changes their API, and yt-dlp needs to be updated to work with these changes:

```bash
pip install --upgrade yt-dlp
```

After updating, restart the Flask server:
```bash
# Stop the server (Ctrl+C)
python app.py
```

#### 2. Check Video Accessibility
Make sure the video is:
- Public (not private or unlisted)
- Accessible in your region (not region-locked)
- Not age-restricted (unless you're logged in)
- Still available (not removed by the uploader)

#### 3. Try Again Later
YouTube may temporarily block requests. Wait a few minutes and try again.

#### 4. Use Cookies (Advanced)
If you have YouTube cookies, you can use them for authentication:

1. Export cookies from your browser (use browser extensions like "Get cookies.txt LOCALLY")
2. Save them to `~/.cookies/youtube_cookies.txt`
3. The app will automatically use them if they exist

#### 5. Check yt-dlp Version
Make sure you have a recent version of yt-dlp:

```bash
pip show yt-dlp
```

Should show version 2024.1.0 or later.

## Other Common Issues

### Model Download Issues
- **Problem**: Model download fails or takes too long
- **Solution**: 
  - Check internet connection
  - Ensure you have ~3GB free disk space
  - Check if Hugging Face is accessible from your network

### Audio Format Issues
- **Problem**: "Audio format not supported" error
- **Solution**: 
  - Ensure FFmpeg is installed: `brew install ffmpeg` (macOS)
  - Check FFmpeg is in PATH: `ffmpeg -version`

### CUDA Out of Memory
- **Problem**: GPU runs out of memory
- **Solution**: 
  - The app automatically falls back to CPU
  - Or use CPU explicitly: Set device to 'cpu' in code

### Server Port Already in Use
- **Problem**: "Port 5000 is in use"
- **Solution**: 
  - Use default port 8080 (already configured)
  - Or set custom port: `PORT=5001 python app.py`

### Slow Transcription
- **Problem**: Transcription takes too long
- **Solution**: 
  - Use GPU if available (much faster)
  - Shorter videos transcribe faster
  - Consider using a smaller model for faster processing

## Getting Help

If you continue to experience issues:

1. Check the server logs for detailed error messages
2. Make sure all dependencies are up to date: `pip install -r requirements.txt --upgrade`
3. Check yt-dlp is updated: `pip install --upgrade yt-dlp`
4. Verify FFmpeg is installed and working: `ffmpeg -version`

