import os
import logging
import base64
import requests
from flask import Flask, render_template, request, jsonify, redirect, url_for
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")
CORS(app)

# Stability AI configuration
STABILITY_API_KEY = os.getenv("STABILITY_API_KEY", "sk-dROIRq9tRgduN73CzlKARmPQreb8Mlm58g3ANvo7AxgejeJ5")
STABILITY_API_URL = "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image"

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/generate-image', methods=['POST'])
def generate_image():
    """Generate image using Stability AI API"""
    try:
        data = request.get_json()
        prompt = data.get('prompt', '')
        width = int(data.get('width', 512))
        height = int(data.get('height', 512))
        
        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400
        
        if not STABILITY_API_KEY:
            return jsonify({'error': 'Stability AI API key not configured'}), 500
        
        # Prepare request to Stability AI
        headers = {
            'Authorization': f'Bearer {STABILITY_API_KEY}',
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }
        
        payload = {
            'text_prompts': [
                {
                    'text': prompt,
                    'weight': 1
                }
            ],
            'cfg_scale': 7,
            'height': height,
            'width': width,
            'samples': 1,
            'steps': 30
        }
        
        logging.debug(f"Sending request to Stability AI with prompt: {prompt}")
        
        # Make request to Stability AI
        response = requests.post(
            STABILITY_API_URL,
            headers=headers,
            json=payload,
            timeout=60
        )
        
        if response.status_code != 200:
            logging.error(f"Stability AI API error: {response.status_code} - {response.text}")
            return jsonify({'error': f'Image generation failed: {response.text}'}), 500
        
        # Extract image data
        response_data = response.json()
        if 'artifacts' not in response_data or not response_data['artifacts']:
            return jsonify({'error': 'No image generated'}), 500
        
        # Get the first generated image
        image_data = response_data['artifacts'][0]['base64']
        
        # Return base64 encoded image
        return jsonify({
            'success': True,
            'image': f"data:image/png;base64,{image_data}",
            'prompt': prompt,
            'resolution': f"{width}x{height}"
        })
        
    except requests.exceptions.Timeout:
        logging.error("Request to Stability AI timed out")
        return jsonify({'error': 'Request timed out. Please try again.'}), 408
    except requests.exceptions.RequestException as e:
        logging.error(f"Request error: {str(e)}")
        return jsonify({'error': 'Network error occurred. Please try again.'}), 500
    except Exception as e:
        logging.error(f"Unexpected error: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred. Please try again.'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)

