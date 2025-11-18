#!/usr/bin/env python3
"""
Script to clear yt-dlp cache
This can help fix 403 Forbidden errors from YouTube
"""

import subprocess
import sys

def clear_ytdlp_cache():
    """Clear yt-dlp cache directory"""
    try:
        result = subprocess.run(
            ['yt-dlp', '--rm-cache-dir'],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            print("✓ yt-dlp cache cleared successfully")
            return True
        else:
            print(f"✗ Error clearing cache: {result.stderr}")
            return False
    except FileNotFoundError:
        print("✗ yt-dlp not found. Make sure it's installed: pip install yt-dlp")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

if __name__ == '__main__':
    print("Clearing yt-dlp cache...")
    if clear_ytdlp_cache():
        print("\nCache cleared! Try downloading YouTube videos again.")
        sys.exit(0)
    else:
        print("\nFailed to clear cache. Please check the error messages above.")
        sys.exit(1)

