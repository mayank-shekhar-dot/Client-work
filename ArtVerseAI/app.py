import os
import logging
import requests
import base64
from io import BytesIO
from flask import Flask, request, jsonify, render_template, render_template_string, send_from_directory
from flask_cors import CORS
from PIL import Image
import json

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "artverse-ai-secret-key")
CORS(app)

# Stability AI configuration
STABILITY_API_KEY = os.environ.get("STABILITY_API_KEY", "dROIRq9tRgduN73CzlKARmPQreb8Mlm58g3ANvo7AxgejeJ5")
STABILITY_API_HOST = "https://api.stability.ai"
STABILITY_API_URL = "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/generate', methods=['POST'])
def generate_image():
    """Generate AI image using Stability AI API"""
    try:
        data = request.get_json()
        prompt = data.get('prompt', '').strip()
        
        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400
            
        if not STABILITY_API_KEY:
            return jsonify({'error': 'Stability AI API key not configured'}), 500
        
        logger.info(f"Generating image for prompt: {prompt}")
        
        # Prepare request to Stability AI
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": f"Bearer {STABILITY_API_KEY}"
        }
        
        payload = {
            "text_prompts": [
                {
                    "text": prompt,
                    "weight": 1
                }
            ],
            "cfg_scale": 7,
            "height": 1024,
            "width": 1024,
            "samples": 1,
            "steps": 30,
            "style_preset": "enhance"
        }
        
        # Make request to Stability AI
        response = requests.post(
            STABILITY_API_URL,
            headers=headers,
            json=payload,
            timeout=60
        )
        
        if response.status_code != 200:
            error_msg = f"Stability AI API error: {response.status_code}"
            try:
                error_detail = response.json()
                error_msg += f" - {error_detail.get('message', 'Unknown error')}"
            except:
                error_msg += f" - {response.text}"
            logger.error(error_msg)
            return jsonify({'error': error_msg}), 500
        
        # Process the response
        response_data = response.json()
        
        if 'artifacts' not in response_data or not response_data['artifacts']:
            return jsonify({'error': 'No image generated'}), 500
        
        # Get the first generated image
        image_data = response_data['artifacts'][0]
        image_base64 = image_data['base64']
        
        # Convert base64 to image and optimize
        image_bytes = base64.b64decode(image_base64)
        image = Image.open(BytesIO(image_bytes))
        
        # Optimize image for web display
        output_buffer = BytesIO()
        image.save(output_buffer, format='JPEG', quality=85, optimize=True)
        optimized_image_bytes = output_buffer.getvalue()
        optimized_base64 = base64.b64encode(optimized_image_bytes).decode('utf-8')
        
        logger.info("Image generated successfully")
        
        return jsonify({
            'success': True,
            'image': f"data:image/jpeg;base64,{optimized_base64}",
            'prompt': prompt
        })
        
    except requests.exceptions.Timeout:
        logger.error("Request timeout")
        return jsonify({'error': 'Request timeout. Please try again.'}), 500
    except requests.exceptions.RequestException as e:
        logger.error(f"Request error: {str(e)}")
        return jsonify({'error': 'Network error. Please check your connection.'}), 500
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred. Please try again.'}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'service': 'ArtVerseAI'})

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    logger.info("Starting ArtVerseAI server...")
    app.run(host='0.0.0.0', port=5000, debug=True)
