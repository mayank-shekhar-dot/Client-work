import os
import logging
import base64
import requests
from flask import Flask, request, jsonify, render_template, render_template_string, send_from_directory
from flask_cors import CORS
import json

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "drawbotics-secret-key")

# Enable CORS for all routes
CORS(app)

# Stability AI API configuration
STABILITY_API_KEY = os.getenv("STABILITY_API_KEY", "sk-Zgk619p3M6ElatGDrDSCkVTyaU8lkbEbqipGtzT1XJVFdlOe")
STABILITY_API_URL = "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate-image', methods=['POST'])
def generate_image():
    """Generate image using Stability AI API"""
    try:
        data = request.get_json()
        
        if not data or 'prompt' not in data:
            return jsonify({'error': 'No prompt provided'}), 400
        
        prompt = data.get('prompt', '').strip()
        style = data.get('style', 'realistic')
        
        if not prompt:
            return jsonify({'error': 'Prompt cannot be empty'}), 400
        
        if not STABILITY_API_KEY:
            return jsonify({'error': 'Stability AI API key not configured'}), 500
        
        # Style modifiers for different art styles
        style_modifiers = {
            'realistic': 'photorealistic, highly detailed, 8k quality',
            'anime': 'anime style, manga artwork, vibrant colors',
            'sketch': 'pencil sketch, hand drawn, artistic sketch',
            'digital_art': 'digital art, concept art, trending on artstation',
            'oil_painting': 'oil painting, classical art style, fine art',
            'watercolor': 'watercolor painting, soft colors, artistic',
            'cyberpunk': 'cyberpunk style, neon lights, futuristic',
            'fantasy': 'fantasy art, magical, ethereal, mystical'
        }
        
        # Enhance prompt with style modifier
        enhanced_prompt = f"{prompt}, {style_modifiers.get(style, style_modifiers['realistic'])}"
        
        # Prepare request to Stability AI
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": f"Bearer {STABILITY_API_KEY}",
        }
        
        payload = {
            "text_prompts": [
                {
                    "text": enhanced_prompt,
                    "weight": 1
                }
            ],
            "cfg_scale": 7,
            "height": 1024,
            "width": 1024,
            "samples": 1,
            "steps": 30,
        }
        
        logging.info(f"Generating image with prompt: {enhanced_prompt}")
        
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
                error_data = response.json()
                if 'message' in error_data:
                    error_msg += f" - {error_data['message']}"
            except:
                pass
            logging.error(error_msg)
            return jsonify({'error': error_msg}), 500
        
        # Parse response
        response_data = response.json()
        
        if 'artifacts' not in response_data or not response_data['artifacts']:
            return jsonify({'error': 'No image generated'}), 500
        
        # Get the base64 image data
        image_data = response_data['artifacts'][0]['base64']
        
        # Return the base64 image data
        return jsonify({
            'success': True,
            'image_data': f"data:image/png;base64,{image_data}",
            'original_prompt': prompt,
            'enhanced_prompt': enhanced_prompt
        })
        
    except requests.exceptions.Timeout:
        logging.error("Request to Stability AI timed out")
        return jsonify({'error': 'Image generation timed out. Please try again.'}), 500
    except requests.exceptions.RequestException as e:
        logging.error(f"Request error: {str(e)}")
        return jsonify({'error': 'Failed to connect to image generation service'}), 500
    except Exception as e:
        logging.error(f"Unexpected error: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred'}), 500

@app.route('/example-prompts', methods=['GET'])
def get_example_prompts():
    """Return example prompts for inspiration"""
    examples = [
        {
            "prompt": "A majestic dragon soaring through cloudy skies at sunset",
            "style": "fantasy"
        },
        {
            "prompt": "A futuristic cityscape with neon lights and flying cars",
            "style": "cyberpunk"
        },
        {
            "prompt": "A serene mountain landscape with a crystal clear lake",
            "style": "realistic"
        },
        {
            "prompt": "A cute anime character with colorful hair in a magical forest",
            "style": "anime"
        },
        {
            "prompt": "An abstract representation of music flowing through space",
            "style": "digital_art"
        },
        {
            "prompt": "A vintage steam locomotive crossing a bridge at dawn",
            "style": "oil_painting"
        },
        {
            "prompt": "A peaceful garden with blooming cherry blossoms",
            "style": "watercolor"
        },
        {
            "prompt": "A detailed architectural sketch of a modern building",
            "style": "sketch"
        }
    ]
    
    return jsonify({'examples': examples})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
