# How to Use Cookies with YouTube Downloads

If you're getting 403 Forbidden errors when downloading YouTube videos, using cookies can help. Cookies allow yt-dlp to authenticate as a logged-in user, which can bypass many restrictions.

## Method 1: Using Browser Extension (Easiest)

### For Chrome/Edge:

1. **Install the extension:**
   - Install [Get cookies.txt LOCALLY](https://chrome.google.com/webstore/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc) extension

2. **Export cookies:**
   - Go to YouTube and make sure you're logged in
   - Click the extension icon
   - Select `youtube.com`
   - Click "Export"
   - Save the file as `cookies.txt`

3. **Place cookies file:**
   ```bash
   mkdir -p ~/.cookies
   mv ~/Downloads/cookies.txt ~/.cookies/youtube_cookies.txt
   ```

### For Firefox:

1. **Install the extension:**
   - Install [cookies.txt](https://addons.mozilla.org/en-US/firefox/addon/cookies-txt/) extension

2. **Export cookies:**
   - Go to YouTube and make sure you're logged in
   - Click the extension icon
   - Select `youtube.com`
   - Click "Export"
   - Save the file as `cookies.txt`

3. **Place cookies file:**
   ```bash
   mkdir -p ~/.cookies
   mv ~/Downloads/cookies.txt ~/.cookies/youtube_cookies.txt
   ```

## Method 2: Using Python Script

1. **Install required package:**
   ```bash
   pip install browser-cookie3
   ```

2. **Create a script to export cookies:**
   ```python
   import browser_cookie3
   import http.cookiejar
   
   # Export cookies from Chrome
   cj = browser_cookie3.chrome(domain_name='youtube.com')
   
   # Save to file
   with open('~/.cookies/youtube_cookies.txt', 'w') as f:
       for cookie in cj:
           f.write(f"{cookie.domain}\t{'TRUE' if cookie.domain_specified else 'FALSE'}\t{cookie.path}\t{'TRUE' if cookie.secure else 'FALSE'}\t{cookie.expires or 0}\t{cookie.name}\t{cookie.value}\n")
   ```

## Method 3: Manual Export (Advanced)

1. **Open browser developer tools:**
   - Press F12 or right-click → Inspect
   - Go to Application/Storage tab
   - Click on Cookies → `https://youtube.com`

2. **Export cookies:**
   - Copy all cookies
   - Save in Netscape format as `~/.cookies/youtube_cookies.txt`

## Verify Cookies Are Working

After placing cookies file, restart the Flask server:

```bash
python app.py
```

The server will automatically detect and use cookies if they're in the correct location:
```
~/.cookies/youtube_cookies.txt
```

You should see a log message:
```
INFO in app: Using cookies file: /path/to/.cookies/youtube_cookies.txt
```

## Troubleshooting

### Cookies Not Working

1. **Check file location:**
   - Make sure file is at `~/.cookies/youtube_cookies.txt`
   - Check file permissions: `chmod 644 ~/.cookies/youtube_cookies.txt`

2. **Update cookies:**
   - Cookies expire! Export fresh cookies if they're old
   - Re-export cookies if you change your YouTube account

3. **Check cookie format:**
   - Cookies should be in Netscape format
   - First line should be: `# Netscape HTTP Cookie File`

### Still Getting 403 Errors

Even with cookies, some videos may still be blocked:
- Age-restricted videos may require login
- Region-locked videos may require VPN
- Some videos may have download restrictions

Try:
1. Update yt-dlp: `pip install --upgrade yt-dlp`
2. Clear cache: `python clear_cache.py`
3. Try a different video to test if cookies are working

## Security Note

⚠️ **Important:** Cookies contain your authentication tokens. Keep them secure:
- Don't share cookies files
- Don't commit them to version control
- Delete old cookies files when no longer needed
- The `.gitignore` file already excludes cookies files

