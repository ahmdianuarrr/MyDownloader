from flask import Flask, request, jsonify, send_file, render_template
from flask_cors import CORS
import yt_dlp
import os
import tempfile
import uuid

app = Flask(__name__)
CORS(app)

# Pastikan folder temp ada untuk menyimpan hasil download sementara
DOWNLOAD_FOLDER = os.path.join(tempfile.gettempdir(), 'opencode_downloader')
if not os.path.exists(DOWNLOAD_FOLDER):
    os.makedirs(DOWNLOAD_FOLDER)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/info', methods=['POST'])
def get_info():
    url = request.json.get('url')
    if not url:
        return jsonify({'error': 'URL is required'}), 400

    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            return jsonify({
                'title': info.get('title'),
                'thumbnail': info.get('thumbnail'),
                'duration': info.get('duration'),
                'uploader': info.get('uploader'),
                'formats': [
                    {'ext': 'mp4', 'label': 'Video (MP4)'},
                    {'ext': 'mp3', 'label': 'Audio (MP3)'}
                ]
            })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/download', methods=['GET'])
def download():
    url = request.args.get('url')
    format_type = request.args.get('format', 'mp4') # 'mp4' atau 'mp3'

    if not url:
        return "URL is required", 400

    filename = f"{uuid.uuid4()}"
    output_path = os.path.join(DOWNLOAD_FOLDER, filename)

    ydl_opts = {
        'outtmpl': f'{output_path}.%(ext)s',
        'quiet': True,
    }

    if format_type == 'mp3':
        ydl_opts.update({
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
        })
    else:
        ydl_opts.update({
            'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
        })

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            # yt-dlp mungkin mengubah ekstensi (misal ke .mp3)
            actual_filename = ydl.prepare_filename(info)
            if format_type == 'mp3':
                actual_filename = os.path.splitext(actual_filename)[0] + '.mp3'
            
            # Kirim file ke user
            response = send_file(
                actual_filename,
                as_attachment=True,
                download_name=f"{info.get('title', 'video')}.{format_type}"
            )
            return response
    except Exception as e:
        return str(e), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
