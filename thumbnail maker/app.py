import os
import base64
import io
from flask import Flask, render_template, request, jsonify, send_file
from PIL import Image
import logging

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "youtube-thumbnail-maker-secret-key")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_image():
    """Handle image upload and return base64 encoded image"""
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image file provided'}), 400
        
        file = request.files['image']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Read and process the image
        image_data = file.read()
        img = Image.open(io.BytesIO(image_data))
        
        # Convert to RGB if necessary
        if img.mode in ('RGBA', 'LA', 'P'):
            img = img.convert('RGB')
        
        # Compress if too large
        if img.width > 2000 or img.height > 2000:
            img.thumbnail((2000, 2000), Image.Resampling.LANCZOS)
        
        # Convert to base64
        buffer = io.BytesIO()
        img.save(buffer, format='JPEG', quality=85)
        img_str = base64.b64encode(buffer.getvalue()).decode()
        
        return jsonify({
            'success': True,
            'image': f'data:image/jpeg;base64,{img_str}',
            'width': img.width,
            'height': img.height
        })
        
    except Exception as e:
        logging.error(f"Upload error: {str(e)}")
        return jsonify({'error': f'Failed to process image: {str(e)}'}), 500

@app.route('/download', methods=['POST'])
def download_thumbnail():
    """Handle thumbnail download"""
    try:
        data = request.get_json()
        if not data or 'image' not in data:
            return jsonify({'error': 'No image data provided'}), 400
        
        # Remove data URL prefix
        image_data = data['image'].split(',')[1]
        image_format = data.get('format', 'png').lower()
        
        # Decode base64
        img_bytes = base64.b64decode(image_data)
        
        # Create response
        buffer = io.BytesIO(img_bytes)
        filename = f'youtube_thumbnail.{image_format}'
        
        return send_file(
            buffer,
            as_attachment=True,
            download_name=filename,
            mimetype=f'image/{image_format}'
        )
        
    except Exception as e:
        logging.error(f"Download error: {str(e)}")
        return jsonify({'error': f'Failed to download image: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
