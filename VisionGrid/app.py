import os
import logging
import base64
import requests
from flask import Flask, request, jsonify, render_template, render_template_string, send_from_directory
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "visiongrid-secret-key-2025")
CORS(app)

# Stability AI configuration
STABILITY_API_KEY = os.getenv("STABILITY_API_KEY", "sk-Zgk619p3M6ElatGDrDSCkVTyaU8lkbEbqipGtzT1XJVFdlOe")
STABILITY_API_URL = "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate-image', methods=['POST'])
def generate_image():
    """Generate AI image using Stability AI API"""
    try:
        data = request.get_json()
        prompt = data.get('prompt', '')
        style_preset = data.get('style_preset', 'enhance')
        
        if not prompt:
            return jsonify({"error": "Prompt is required"}), 400
        
        if STABILITY_API_KEY == "your-key-here":
            return jsonify({"error": "Stability AI API key not configured"}), 500
        
        # Prepare request headers
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": f"Bearer {STABILITY_API_KEY}"
        }
        
        # Prepare request body
        body = {
            "text_prompts": [
                {
                    "text": prompt,
                    "weight": 1.0
                }
            ],
            "cfg_scale": 7,
            "height": 1024,
            "width": 1024,
            "samples": 1,
            "steps": 20,
            "style_preset": style_preset
        }
        
        logging.debug(f"Generating image with prompt: {prompt}")
        
        # Make API request
        response = requests.post(
            STABILITY_API_URL,
            headers=headers,
            json=body,
            timeout=60
        )
        
        if response.status_code != 200:
            error_msg = f"Stability AI API error: {response.status_code}"
            if response.text:
                error_msg += f" - {response.text}"
            logging.error(error_msg)
            return jsonify({"error": error_msg}), 500
        
        # Parse response
        response_data = response.json()
        
        if 'artifacts' not in response_data or not response_data['artifacts']:
            return jsonify({"error": "No image generated"}), 500
        
        # Get the first generated image
        image_data = response_data['artifacts'][0]
        base64_image = image_data['base64']
        
        # Return the base64 image
        return jsonify({
            "success": True,
            "image": f"data:image/png;base64,{base64_image}",
            "prompt": prompt,
            "style_preset": style_preset
        })
        
    except requests.exceptions.RequestException as e:
        logging.error(f"Request error: {str(e)}")
        return jsonify({"error": f"Network error: {str(e)}"}), 500
    except Exception as e:
        logging.error(f"Unexpected error: {str(e)}")
        return jsonify({"error": f"Server error: {str(e)}"}), 500

@app.route('/api/filters', methods=['GET'])
def get_filters():
    """Get available style presets for image generation"""
    filters = [
        {"id": "enhance", "name": "Enhanced", "description": "Enhanced details and quality"},
        {"id": "anime", "name": "Anime", "description": "Anime/manga style"},
        {"id": "photographic", "name": "Photographic", "description": "Realistic photography"},
        {"id": "digital-art", "name": "Digital Art", "description": "Digital artwork style"},
        {"id": "comic-book", "name": "Comic Book", "description": "Comic book illustration"},
        {"id": "fantasy-art", "name": "Fantasy Art", "description": "Fantasy and magical themes"},
        {"id": "line-art", "name": "Line Art", "description": "Clean line art style"},
        {"id": "analog-film", "name": "Analog Film", "description": "Vintage film photography"},
        {"id": "neon-punk", "name": "Neon Punk", "description": "Cyberpunk neon aesthetics"},
        {"id": "isometric", "name": "Isometric", "description": "Isometric 3D style"}
    ]
    return jsonify({"filters": filters})

if __name__ == '__main__':
    logging.info("Starting VisionGrid backend server...")
    app.run(host='0.0.0.0', port=5000, debug=True)
