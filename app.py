#!/usr/bin/env python3
"""
Flask web application for Whisper Large V3 Audio Transcription
"""

import os
import tempfile
import shutil
from pathlib import Path
from typing import Optional
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
import yt_dlp
from transcribe import WhisperTranscriber

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max file size
app.config['UPLOAD_FOLDER'] = tempfile.mkdtemp()
app.config['SECRET_KEY'] = os.urandom(24)

# Initialize transcriber (lazy loading)
transcriber = None

def get_transcriber():
    """Lazy load transcriber to avoid loading model on startup"""
    global transcriber
    if transcriber is None:
        app.logger.info("Loading Whisper Large V3 model (first time may take a few minutes to download ~3GB)...")
        # Set verbose=False for web app to reduce console output
        transcriber = WhisperTranscriber(verbose=False)
        app.logger.info("Whisper model loaded and ready!")
    return transcriber

def download_youtube_audio(url: str) -> str:
    """
    Download audio from YouTube URL
    
    Args:
        url: YouTube URL
        
    Returns:
        Path to downloaded audio file
    """
    import time
    
    # Get files before download
    files_before = set(os.listdir(app.config['UPLOAD_FOLDER']))
    
    # Enhanced yt-dlp options to handle YouTube's protection
    # Try multiple format selectors to find one that works
    # Strategy: Try audio-only formats first, then fall back to video formats
    format_selectors = [
        'bestaudio[ext=m4a]/bestaudio[ext=mp3]/bestaudio/best',
        'bestaudio/best',
        'best[height<=480]',  # Try lower quality video if audio-only fails
        'worst',  # Last resort: worst quality
    ]
    
    # Base configuration - will be modified based on cookies availability
    ydl_opts_base = {
        'outtmpl': os.path.join(app.config['UPLOAD_FOLDER'], '%(id)s.%(ext)s'),
        'quiet': False,
        'no_warnings': False,
        'extract_flat': False,
        # Retry options
        'retries': 10,
        'fragment_retries': 10,
        'file_access_retries': 3,
        'ignoreerrors': False,
        # Post-processors to extract audio
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'wav',
            'preferredquality': '192',
        }],
        # Verbose for debugging
        'verbose': False,
        # Additional options
        'noplaylist': True,
    }
    
    # Add headers only if not using cookies (cookies provide authentication)
    # When using cookies, let yt-dlp handle headers automatically
    
    # Try to use cookies if available (highly recommended for YouTube)
    # Check multiple possible locations and names for cookies file
    # Priority: Project directory first, then home directory
    app_dir = os.path.dirname(os.path.abspath(__file__))
    cookie_files = [
        # Project directory (highest priority - most common location)
        os.path.join(app_dir, '.cookies', 'www.youtube.com_cookies.txt'),
        os.path.join(app_dir, '.cookies', 'youtube_cookies.txt'),
        os.path.join(app_dir, '.cookies', 'cookies.txt'),
        # Home directory
        os.path.expanduser('~/.cookies/www.youtube.com_cookies.txt'),
        os.path.expanduser('~/.cookies/youtube_cookies.txt'),
        os.path.expanduser('~/.cookies/cookies.txt'),
    ]
    
    cookie_file = None
    for cookie_path in cookie_files:
        if os.path.exists(cookie_path):
            cookie_file = cookie_path
            break
    
    # Configure extractor based on whether cookies are available
    if cookie_file:
        ydl_opts_base['cookiefile'] = cookie_file
        app.logger.info(f"✓ Using cookies file: {cookie_file}")
        # When using cookies, only use web client (android/ios don't support cookies)
        # Don't set extractor_args - let yt-dlp use default web client with cookies
        # Remove any extractor_args that might interfere
    else:
        app.logger.warning(
            f"⚠ No cookies file found. Checked locations:\n"
            f"  - {os.path.join(app_dir, '.cookies', 'www.youtube.com_cookies.txt')}\n"
            f"  - {os.path.expanduser('~/.cookies/youtube_cookies.txt')}\n"
            "YouTube may block requests without cookies. "
            "See COOKIES_SETUP.md for instructions on how to set up cookies."
        )
        # Without cookies, add headers and try different clients
        ydl_opts_base['http_headers'] = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': '*/*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        # Without cookies, try different clients
        ydl_opts_base['extractor_args'] = {
            'youtube': {
                'player_client': ['android', 'ios', 'web', 'mweb'],
            }
        }
    
    # Try different format selectors until one works
    last_error = None
    for format_selector in format_selectors:
        ydl_opts = ydl_opts_base.copy()
        ydl_opts['format'] = format_selector
        
        try:
            app.logger.info(f"Trying format selector: {format_selector}")
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # Extract video info first
                app.logger.info(f"Extracting info for URL: {url}")
                info = ydl.extract_info(url, download=False)
                video_id = info.get('id', 'unknown')
                app.logger.info(f"Video ID: {video_id}, Title: {info.get('title', 'Unknown')}")
                
                # Get available formats
                formats = info.get('formats', [])
                app.logger.info(f"Available formats: {len(formats)}")
                
                # Download the audio
                app.logger.info("Starting download...")
                ydl.download([url])
                
                # Wait for file to be written
                import time
                time.sleep(2)
                
                # Check if download was successful
                files_after = set(os.listdir(app.config['UPLOAD_FOLDER']))
                new_files = files_after - files_before
                
                app.logger.info(f"New files after download: {new_files}")
                
                # Find the downloaded file
                for filename in new_files:
                    if filename.startswith(video_id) or video_id in filename:
                        full_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                        # Check if it's an audio file
                        if any(filename.lower().endswith(ext) for ext in ['.wav', '.mp3', '.m4a', '.ogg', '.flac', '.opus', '.webm', '.mka']):
                            app.logger.info(f"Found downloaded file: {full_path}")
                            return full_path
                
                # Fallback: check for .wav file with video_id
                downloaded_file = os.path.join(app.config['UPLOAD_FOLDER'], f'{video_id}.wav')
                if os.path.exists(downloaded_file):
                    return downloaded_file
                
                # Last resort: find any new audio file
                for filename in new_files:
                    full_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    if any(filename.lower().endswith(ext) for ext in ['.wav', '.mp3', '.m4a', '.ogg', '.flac', '.opus', '.webm', '.mka']):
                        if os.path.exists(full_path):
                            app.logger.info(f"Found downloaded file (fallback): {full_path}")
                            return full_path
                
                # If we get here, download didn't work but no error was raised
                raise FileNotFoundError(
                    f"Downloaded file not found. Video ID: {video_id}. "
                    f"New files: {new_files}. "
                    f"All files: {files_after}"
                )
        except yt_dlp.utils.DownloadError as e:
            error_msg = str(e)
            app.logger.warning(f"Format selector {format_selector} failed: {error_msg}")
            last_error = e
            # If it's a 403 error or extraction error, try next format selector
            if '403' in error_msg or 'Forbidden' in error_msg or 'Failed to extract' in error_msg or 'player response' in error_msg:
                continue
            else:
                # For other errors, try next format selector too (more resilient)
                if len(format_selectors) > format_selectors.index(format_selector) + 1:
                    continue
                else:
                    # Last format selector failed, raise error
                    raise
        except Exception as e:
            app.logger.warning(f"Format selector {format_selector} failed with exception: {str(e)}")
            last_error = e
            # Try next format selector
            continue
    
    # If all format selectors failed, raise the last error
    if last_error:
        error_msg = str(last_error)
        app.logger.error(f"All format selectors failed. Last error: {error_msg}")
        
        # Provide helpful error messages
        if '403' in error_msg or 'Forbidden' in error_msg:
            raise Exception(
                "YouTube returned 403 Forbidden. This usually means:\n"
                "1. YouTube has blocked the request (try updating yt-dlp: pip install --upgrade yt-dlp)\n"
                "2. The video may be age-restricted or region-locked\n"
                "3. YouTube may have changed their API (yt-dlp needs to be updated)\n"
                "4. You may need to use cookies for authentication\n"
                "Please try:\n"
                "1. Update yt-dlp: pip install --upgrade yt-dlp\n"
                "2. Clear yt-dlp cache: python clear_cache.py or yt-dlp --rm-cache-dir\n"
                "3. Use cookies: Export cookies from browser and place in ~/.cookies/youtube_cookies.txt\n"
                "4. Try a different video (some videos may be blocked or restricted)"
            )
        elif 'Failed to extract' in error_msg or 'player response' in error_msg or 'JSONDecodeError' in error_msg or 'unable to extract' in error_msg:
            # YouTube is blocking requests or returning invalid responses
            # Check for cookies in multiple locations (same as in download function)
            app_dir = os.path.dirname(os.path.abspath(__file__))
            cookie_files = [
                os.path.join(app_dir, '.cookies', 'www.youtube.com_cookies.txt'),
                os.path.join(app_dir, '.cookies', 'youtube_cookies.txt'),
                os.path.expanduser('~/.cookies/www.youtube.com_cookies.txt'),
                os.path.expanduser('~/.cookies/youtube_cookies.txt'),
            ]
            has_cookies = any(os.path.exists(cf) for cf in cookie_files)
            cookie_file = next((cf for cf in cookie_files if os.path.exists(cf)), None)
            
            if not has_cookies:
                raise Exception(
                    "⚠️ YouTube requires cookies for authentication.\n\n"
                    "Without cookies, YouTube blocks all requests. This is a YouTube security measure.\n\n"
                    "🔧 Solution: Set up cookies\n\n"
                    "1. Install browser extension:\n"
                    "   - Chrome: https://chrome.google.com/webstore/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc\n"
                    "   - Firefox: https://addons.mozilla.org/en-US/firefox/addon/cookies-txt/\n\n"
                    "2. Export cookies:\n"
                    "   - Go to YouTube and log in\n"
                    "   - Click extension icon\n"
                    "   - Select youtube.com\n"
                    "   - Export cookies\n\n"
                    "3. Save cookies:\n"
                    "   mkdir -p ~/.cookies\n"
                    "   mv ~/Downloads/cookies.txt ~/.cookies/youtube_cookies.txt\n\n"
                    "4. Restart server and try again\n\n"
                    "📖 See COOKIES_SETUP.md for detailed instructions"
                )
            else:
                raise Exception(
                    "⚠️ YouTube is blocking requests even with cookies.\n\n"
                    "This may mean:\n"
                    "1. Cookies are expired (export fresh cookies)\n"
                    "2. Cookies are invalid (check file format)\n"
                    "3. YouTube changed their API (update yt-dlp)\n"
                    "4. Video requires special permissions\n\n"
                    "🔧 Try:\n"
                    "1. Export fresh cookies from browser\n"
                    "2. Update yt-dlp: pip install --upgrade yt-dlp\n"
                    "3. Clear cache: python clear_cache.py\n"
                    "4. Try a different video\n"
                    f"5. Check cookies file: {cookie_file if cookie_file else '~/.cookies/youtube_cookies.txt or .cookies/www.youtube.com_cookies.txt'}"
                )
        elif 'Private video' in error_msg:
            raise Exception("This video is private and cannot be downloaded.")
        elif 'Video unavailable' in error_msg:
            raise Exception("This video is unavailable. It may have been removed or is region-locked.")
        else:
            raise Exception(f"YouTube download error: {error_msg}")
    
    raise Exception("Failed to download YouTube audio: All format selectors failed")

@app.route('/')
def index():
    """Render main page"""
    return render_template('index.html')

@app.route('/api/transcribe', methods=['POST'])
def transcribe():
    """API endpoint for transcription"""
    audio_path = None
    try:
        # Check if it's a JSON request (YouTube URL) or FormData (file upload)
        if request.is_json:
            # YouTube URL handling
            data = request.get_json()
            if not data:
                return jsonify({'error': 'Invalid request'}), 400
            
            youtube_url = data.get('youtube_url', '')
            language = data.get('language') if data.get('language') else None
            
            if not youtube_url:
                return jsonify({'error': 'YouTube URL is required'}), 400
            
            if not youtube_url.startswith(('http://', 'https://')):
                return jsonify({'error': 'Invalid URL'}), 400
            
            try:
                audio_path = download_youtube_audio(youtube_url)
            except Exception as e:
                error_message = str(e)
                # Clean up the error message for user display
                if 'YouTube download error' in error_message:
                    error_message = error_message.replace('YouTube download error: ', '')
                return jsonify({'error': error_message}), 400
        else:
            # File upload handling
            if 'file' not in request.files:
                return jsonify({'error': 'No file provided'}), 400
            
            file = request.files['file']
            if file.filename == '':
                return jsonify({'error': 'No file selected'}), 400
            
            language = request.form.get('language') if request.form.get('language') else None
            filename = secure_filename(file.filename)
            audio_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(audio_path)
        
        if not audio_path or not os.path.exists(audio_path):
            return jsonify({'error': 'Audio file not found'}), 400
        
        # Transcribe
        app.logger.info(f"Starting transcription for: {audio_path}")
        # Get audio duration for logging
        try:
            import librosa
            audio_data, sr = librosa.load(audio_path, sr=16000)
            duration = len(audio_data) / sr
            app.logger.info(f"Audio duration: {duration:.2f} seconds ({duration/60:.2f} minutes)")
            app.logger.info(f"Transcription may take {duration/10:.1f}-{duration/5:.1f} seconds...")
        except Exception as e:
            app.logger.warning(f"Could not determine audio duration: {e}")
        
        transcriber_instance = get_transcriber()
        app.logger.info("Starting Whisper transcription...")
        text = transcriber_instance.transcribe_file(audio_path, language=language)
        app.logger.info(f"Transcription completed! Text length: {len(text)} characters")
        
        # Clean up uploaded file
        try:
            if os.path.exists(audio_path):
                os.remove(audio_path)
        except Exception as e:
            app.logger.warning(f'Failed to clean up file: {e}')
        
        return jsonify({
            'success': True,
            'text': text
        })
        
    except Exception as e:
        # Clean up on error
        try:
            if audio_path and os.path.exists(audio_path):
                os.remove(audio_path)
        except:
            pass
        
        app.logger.error(f'Transcription error: {str(e)}')
        return jsonify({'error': str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({'status': 'ok'})

if __name__ == '__main__':
    # Create upload folder if it doesn't exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Clean up on exit
    import atexit
    def cleanup():
        if os.path.exists(app.config['UPLOAD_FOLDER']):
            shutil.rmtree(app.config['UPLOAD_FOLDER'])
    atexit.register(cleanup)
    
    # Get port from environment variable or use default 8080 (5000 is often used by AirPlay on macOS)
    port = int(os.environ.get('PORT', 8080))
    host = os.environ.get('HOST', '0.0.0.0')
    
    print(f"Starting server on http://{host}:{port}")
    print(f"Open your browser and navigate to: http://localhost:{port}")
    
    app.run(debug=True, host=host, port=port)

