// Check if cookies are available (this is a client-side check, actual check happens on server)
// We'll show a warning for YouTube tab
function checkCookiesWarning() {
    // Show warning for YouTube tab (server will check actual cookies)
    const youtubeTab = document.getElementById('youtube-tab');
    const warning = document.getElementById('youtube-warning');
    if (youtubeTab && warning) {
        // Show warning by default for YouTube (since cookies are usually required)
        warning.style.display = 'flex';
    }
}

// Tab switching
document.querySelectorAll('.tab-button').forEach(button => {
    button.addEventListener('click', () => {
        const tab = button.dataset.tab;
        
        // Update buttons
        document.querySelectorAll('.tab-button').forEach(btn => btn.classList.remove('active'));
        button.classList.add('active');
        
        // Update content
        document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));
        document.getElementById(`${tab}-tab`).classList.add('active');
        
        // Show/hide warning based on tab
        const warning = document.getElementById('youtube-warning');
        if (warning) {
            if (tab === 'youtube') {
                warning.style.display = 'flex';
            } else {
                warning.style.display = 'none';
            }
        }
        
        // Reset states
        resetUI();
    });
});

// Check cookies warning on page load
document.addEventListener('DOMContentLoaded', checkCookiesWarning);

// File input handling
const fileInput = document.getElementById('audio-file');
const fileLabel = fileInput.nextElementSibling;
const fileInfo = document.getElementById('file-info');
const fileName = document.getElementById('file-name');
const fileRemove = document.getElementById('file-remove');
const transcribeFileButton = document.getElementById('transcribe-file');

fileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
        fileName.textContent = file.name;
        fileInfo.style.display = 'flex';
        fileLabel.style.display = 'none';
        transcribeFileButton.style.display = 'inline-flex';
    }
});

fileRemove.addEventListener('click', () => {
    fileInput.value = '';
    fileInfo.style.display = 'none';
    fileLabel.style.display = 'block';
    transcribeFileButton.style.display = 'none';
});

// Drag and drop
const fileArea = document.querySelector('.file-area');

fileArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    fileArea.classList.add('dragover');
});

fileArea.addEventListener('dragleave', () => {
    fileArea.classList.remove('dragover');
});

fileArea.addEventListener('drop', (e) => {
    e.preventDefault();
    fileArea.classList.remove('dragover');
    
    const file = e.dataTransfer.files[0];
    if (file && file.type.startsWith('audio/')) {
        fileInput.files = e.dataTransfer.files;
        fileName.textContent = file.name;
        fileInfo.style.display = 'flex';
        fileLabel.style.display = 'none';
        transcribeFileButton.style.display = 'inline-flex';
    } else {
        showError('Please drop an audio file');
    }
});

// YouTube transcription
const transcribeYouTubeButton = document.getElementById('transcribe-youtube');
const youtubeUrlInput = document.getElementById('youtube-url');

const handleYouTubeTranscribe = () => {
    const url = youtubeUrlInput.value.trim();
    if (!url) {
        showError('Please enter a YouTube URL');
        return;
    }
    
    if (!isValidYouTubeUrl(url)) {
        showError('Please enter a valid YouTube URL');
        return;
    }
    
    transcribe('youtube', { youtube_url: url });
};

transcribeYouTubeButton.addEventListener('click', handleYouTubeTranscribe);

// Allow Enter key to submit YouTube URL
youtubeUrlInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
        handleYouTubeTranscribe();
    }
});

// File transcription
document.getElementById('transcribe-file').addEventListener('click', () => {
    const file = fileInput.files[0];
    if (!file) {
        showError('Please select an audio file');
        return;
    }
    
    transcribe('file', { file: file });
});

// Copy button
document.getElementById('copy-button').addEventListener('click', () => {
    const text = document.getElementById('result-content').textContent;
    navigator.clipboard.writeText(text).then(() => {
        const button = document.getElementById('copy-button');
        const originalText = button.innerHTML;
        button.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="20 6 9 17 4 12"></polyline></svg>Copied!';
        button.style.color = '#10B981';
        setTimeout(() => {
            button.innerHTML = originalText;
            button.style.color = '';
        }, 2000);
    });
});

// Download button
document.getElementById('download-button').addEventListener('click', () => {
    const text = document.getElementById('result-content').textContent;
    const blob = new Blob([text], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'transcription.txt';
    a.click();
    URL.revokeObjectURL(url);
});

// Transcription function
async function transcribe(type, data) {
    // Disable buttons during transcription
    const youtubeButton = document.getElementById('transcribe-youtube');
    const fileButton = document.getElementById('transcribe-file');
    
    youtubeButton.disabled = true;
    fileButton.disabled = true;
    
    resetUI();
    showLoading(type === 'youtube' ? 'Downloading video from YouTube...' : 'Preparing transcription...');
    
    const language = document.getElementById('language').value;
    
    try {
        let response;
        
        if (type === 'youtube') {
            updateLoadingStatus('Downloading audio from YouTube... This may take a few minutes.');
            
            response = await fetch('/api/transcribe', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    youtube_url: data.youtube_url,
                    language: language || null,
                }),
            });
        } else {
            updateLoadingStatus('Processing audio file...');
            
            const formData = new FormData();
            formData.append('file', data.file);
            if (language) {
                formData.append('language', language);
            }
            
            response = await fetch('/api/transcribe', {
                method: 'POST',
                body: formData,
            });
        }
        
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({ error: 'Unknown error' }));
            throw new Error(errorData.error || `Server error: ${response.status}`);
        }
        
        updateLoadingStatus('Transcribing audio... This may take several minutes for long files.');
        
        const result = await response.json();
        
        if (!result.success) {
            throw new Error(result.error || 'Transcription failed');
        }
        
        if (!result.text || result.text.trim() === '') {
            throw new Error('Transcription returned empty result. Please try again.');
        }
        
        showResult(result.text);
    } catch (error) {
        console.error('Transcription error:', error);
        let errorMessage = error.message || 'An unexpected error occurred';
        
        // Provide more helpful error messages
        if (errorMessage.includes('403') || errorMessage.includes('Forbidden')) {
            errorMessage = 'YouTube returned 403 Forbidden. Please try:\n1. Update yt-dlp: pip install --upgrade yt-dlp\n2. Use cookies (see COOKIES_SETUP.md)\n3. Check if the video is accessible\n4. Try again in a few minutes';
        } else if (errorMessage.includes('Failed to extract') || errorMessage.includes('player response') || errorMessage.includes('JSONDecodeError')) {
            // YouTube is blocking requests - cookies are usually required
            if (errorMessage.includes('cookies')) {
                errorMessage = errorMessage; // Keep the detailed message from server
            } else {
                errorMessage = 'YouTube is blocking requests. This usually requires cookies.\n\nPlease:\n1. Export cookies from your browser (see COOKIES_SETUP.md)\n2. Place them in ~/.cookies/youtube_cookies.txt\n3. Update yt-dlp: pip install --upgrade yt-dlp\n4. Try again';
            }
        } else if (errorMessage.includes('YouTube download') || errorMessage.includes('yt-dlp')) {
            // Keep the detailed error message from server
            if (errorMessage.includes('update yt-dlp') || errorMessage.includes('cookies')) {
                errorMessage = errorMessage; // Keep as is, it has helpful instructions
            } else {
                errorMessage = 'Failed to download video from YouTube. Please check the URL and try again.';
            }
        } else if (errorMessage.includes('Private video')) {
            errorMessage = 'This video is private and cannot be downloaded.';
        } else if (errorMessage.includes('Video unavailable')) {
            errorMessage = 'This video is unavailable. It may have been removed or is region-locked.';
        } else if (errorMessage.includes('network') || errorMessage.includes('fetch')) {
            errorMessage = 'Network error. Please check your connection and try again.';
        } else if (errorMessage.includes('timeout')) {
            errorMessage = 'Request timed out. The video might be too long. Please try a shorter video.';
        }
        
        showError(errorMessage);
    } finally {
        // Re-enable buttons
        youtubeButton.disabled = false;
        fileButton.disabled = false;
    }
}

// UI helpers
function resetUI() {
    document.getElementById('loading-section').style.display = 'none';
    document.getElementById('result-section').style.display = 'none';
    document.getElementById('error-section').style.display = 'none';
}

function showLoading(status) {
    document.getElementById('loading-section').style.display = 'block';
    document.getElementById('loading-status').textContent = status || 'Processing audio...';
    document.getElementById('result-section').style.display = 'none';
    document.getElementById('error-section').style.display = 'none';
    
    // Scroll to loading section
    document.getElementById('loading-section').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function updateLoadingStatus(status) {
    const statusElement = document.getElementById('loading-status');
    if (statusElement) {
        statusElement.textContent = status;
    }
}

function showResult(text) {
    document.getElementById('loading-section').style.display = 'none';
    document.getElementById('result-section').style.display = 'block';
    document.getElementById('result-content').textContent = text;
    document.getElementById('error-section').style.display = 'none';
    
    // Scroll to result section
    document.getElementById('result-section').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function showError(message) {
    document.getElementById('loading-section').style.display = 'none';
    document.getElementById('result-section').style.display = 'none';
    document.getElementById('error-section').style.display = 'block';
    document.getElementById('error-text').textContent = message;
    
    // Scroll to error section
    document.getElementById('error-section').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

// YouTube URL validation
function isValidYouTubeUrl(url) {
    const patterns = [
        /^https?:\/\/(www\.)?(youtube\.com|youtu\.be)\/.+/,
        /^https?:\/\/(www\.)?youtube\.com\/watch\?v=.+/,
        /^https?:\/\/youtu\.be\/.+/,
    ];
    
    return patterns.some(pattern => pattern.test(url));
}

