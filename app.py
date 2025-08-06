from flask import Flask, render_template, request, redirect, url_for, Response, flash, send_file
import requests
from bs4 import BeautifulSoup
import re
import uuid
import json
import subprocess
import os
import shutil

app = Flask(__name__, template_folder='templates')
app.secret_key = 'your_secret_key_here'
app.config['TEMP_FOLDER'] = 'temp'

# Create temp directory if not exists
if not os.path.exists(app.config['TEMP_FOLDER']):
    os.makedirs(app.config['TEMP_FOLDER'])

def validate_snapchat_url(url):
    """Validate Snapchat URL format"""
    patterns = [
        r'^https?://(www\.)?snapchat\.com/add/.+',
        r'^https?://(www\.)?snapchat\.com/.+/story/.+',
        r'^https?://(www\.)?snapchat\.com/t/.+',
        r'^https?://(www\.)?snapchat\.com/p/[a-f0-9-]+/\d+',
        r'^https?://(www\.)?snapchat\.com/spotlight/[A-Za-z0-9_-]{22,}'
    ]
    return any(re.match(pattern, url) for pattern in patterns)

def find_media_url(data):
    """Recursively search for mediaUrl in JSON data"""
    if isinstance(data, dict):
        # Prioritize direct media sources first
        for key in ['mediaUrl', 'mediaUrlHd', 'mediaUrlHigh', 'originalMediaUrl']:
            if key in data and isinstance(data[key], str):
                return data[key]
        
        # Then search deeper in the structure
        for key, value in data.items():
            if key.lower() in ['media', 'videomediaref', 'storymedia']:
                result = find_media_url(value)
                if result:
                    return result
            result = find_media_url(value)
            if result:
                return result
    elif isinstance(data, list):
        for item in data:
            result = find_media_url(item)
            if result:
                return result
    return None

def get_snapchat_video(url):
    """Extract video URL from Snapchat page"""
    try:
        # Use mobile user agent to get original media
        headers = {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 10; SM-G981B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/80.0.3987.162 Mobile Safari/537.36',
            'Referer': 'https://www.snapchat.com/',
            'Accept-Language': 'en-US,en;q=0.9'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        script_tag = soup.find('script', {'id': '__NEXT_DATA__'})
        
        if script_tag:
            json_data = json.loads(script_tag.string)
            media_url = find_media_url(json_data)
            if media_url:
                return media_url
        raise Exception("Could not find video URL in page data")

    except Exception as e:
        print(f"Error fetching Snapchat video: {str(e)}")
        return None

def get_video_info(url):
    command = [
        'yt-dlp',
        '--dump-json',
        '--skip-download',
        url
    ]
    
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        return json.loads(result.stdout)
    except Exception as e:
        print(f"Error getting video info: {str(e)}")
        return None

@app.route('/', methods=['GET', 'POST'])
def home():
    video_info = None
    if request.method == 'POST':
        url = request.form.get('url')
        if not url:
            flash('Please enter a valid Snapchat URL', 'error')
            return render_template('index.html')
        
        if 'download' in request.form:
            # Generate unique filename
            filename = f"snap_{uuid.uuid4().hex}.mp4"
            output_path = os.path.join(app.config['TEMP_FOLDER'], filename)
            
            # Use yt-dlp to download video
            command = [
                'yt-dlp',
                '-o', output_path,
                '--format', 'best',
                url
            ]
            
            result = subprocess.run(command, capture_output=True, text=True)
            
            if result.returncode != 0:
                flash('Error downloading video. Please check the URL.', 'error')
                return render_template('index.html')
            
            return send_file(output_path, as_attachment=True)
        else:
            # Preview request
            video_info = get_video_info(url)
            if not video_info:
                flash('Could not retrieve video information', 'error')
    
    return render_template('index.html', video_info=video_info)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/privacy')
def privacy():
    return render_template('privacy.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/', methods=['GET', 'POST'])
def index():
    try:
        if request.method == 'POST':
            url = request.form.get('url')
            if not validate_snapchat_url(url):
                flash('Invalid Snapchat URL format!', 'danger')
                return redirect(url_for('index'))
            return redirect(url_for('preview', url=url))
        
        # Explicitly render the template
        return render_template('index.html')
    
    except Exception as e:
        return f"Error loading page: {str(e)}", 500

# New route to proxy video content for preview
@app.route('/proxy')
def proxy():
    try:
        url = request.args.get('url')
        if not url:
            return Response(status=400)
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Referer': 'https://www.snapchat.com/',
            'Range': request.headers.get('Range', '')
        }

        req = requests.get(url, headers=headers, stream=True)
        return Response(
            req.iter_content(chunk_size=1024*1024),
            headers=dict(req.headers),
            status=req.status_code,
            content_type=req.headers.get('Content-Type', 'video/mp4')
        )
    except Exception as e:
        print(f"Proxy error: {str(e)}")
        return Response(status=500)

@app.route('/preview')
def preview():
    url = request.args.get('url')
    if not url or not validate_snapchat_url(url):
        flash('Invalid Snapchat URL!', 'danger')
        return redirect(url_for('index'))
    
    try:
        video_url = get_snapchat_video(url)
        if not video_url:
            raise Exception("Video content not found in the page")
            
        # Use proxy URL for preview to handle CORS and streaming
        proxy_url = url_for('proxy', url=video_url)
        
        return render_template('preview.html',
                            original_url=url,
                            download_url=url_for('download', url=url),
                            preview_url=proxy_url)
    except Exception as e:
        flash(f'Error loading video: {str(e)}', 'danger')
        return redirect(url_for('index'))
    
    
def check_ffmpeg():
    try:
        result = subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True)
        return result.returncode == 0
    except:
        return False

def remove_watermark(input_path, output_path):
    """Remove watermark from video using FFmpeg"""
    # Create a temporary file for processing
    temp_output = f"{input_path}_temp.mp4"
    
    # Method 1: Crop bottom where watermark usually appears (adjust values as needed)
    # This crops 10% from the bottom of the video
    crop_command = [
        'ffmpeg',
        '-i', input_path,
        '-vf', 'crop=in_w:in_h*0.9:0:0',  # crop width:height:x:y
        '-c:a', 'copy',  # copy audio stream
        '-y',  # overwrite output
        temp_output
    ]
    
    try:
        result = subprocess.run(crop_command, capture_output=True, text=True)
        if result.returncode == 0:
            # Move the processed file to the output path
            shutil.move(temp_output, output_path)
            return True
        else:
            # If cropping fails, try method 2: blur the bottom area
            blur_command = [
                'ffmpeg',
                '-i', input_path,
                '-vf', 'split[original][copy];[copy]crop=in_w:in_h*0.1:0:in_h*0.9,blur=20:20[blurred];[original][blurred]overlay=0:in_h*0.9',
                '-c:a', 'copy',
                '-y',
                temp_output
            ]
            result = subprocess.run(blur_command, capture_output=True, text=True)
            if result.returncode == 0:
                shutil.move(temp_output, output_path)
                return True
            
            # If both methods fail, just return the original
            shutil.copy(input_path, output_path)
            return False
    except Exception as e:
        print(f"Error removing watermark: {str(e)}")
        # If processing fails, return the original
        shutil.copy(input_path, output_path)
        return False

@app.route('/download')
def download():
    url = request.args.get('url')
    if not url or not validate_snapchat_url(url):
        flash('Invalid Snapchat URL!', 'danger')
        return redirect(url_for('index'))
    
    try:
        # Generate unique filenames
        temp_filename = f"snap_temp_{uuid.uuid4().hex}.mp4"
        final_filename = f"snap_{uuid.uuid4().hex}.mp4"
        temp_path = os.path.join(app.config['TEMP_FOLDER'], temp_filename)
        final_path = os.path.join(app.config['TEMP_FOLDER'], final_filename)
        
        # Download video with yt-dlp
        command = [
            'yt-dlp',
            '-o', temp_path,
            '--format', 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            '--merge-output-format', 'mp4',
            '--referer', 'https://www.snapchat.com/',
            '--user-agent', 'Mozilla/5.0 (Linux; Android 10; SM-G981B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/80.0.3987.162 Mobile Safari/537.36',
            url
        ]
        
        result = subprocess.run(command, capture_output=True, text=True)
        
        if result.returncode != 0:
            flash('Error downloading video. Please check the URL.', 'error')
            return redirect(url_for('index'))
        
        # Check if FFmpeg is available
        if check_ffmpeg():
            # Process video to remove watermark
            remove_watermark(temp_path, final_path)
            # Clean up temporary file
            if os.path.exists(temp_path):
                os.remove(temp_path)
        else:
            # If FFmpeg is not available, use the original video
            final_path = temp_path
            flash('FFmpeg not available. Watermark could not be removed.', 'warning')
        
        return send_file(final_path, as_attachment=True)

    except Exception as e:
        flash(f'Download failed: {str(e)}', 'danger')
        return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True, port=5000, use_reloader=True)