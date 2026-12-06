import os
import logging
import base64
import requests
from flask import Flask, request, jsonify, send_from_directory
from werkzeug.middleware.proxy_fix import ProxyFix

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "default_secret_key")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
STABILITY_API_KEY = os.environ.get("STABILITY_API_KEY", "sk-dROIRq9tRgduN73CzlKARmPQreb8Mlm58g3ANvo7AxgejeJ5")

TOGETHER_API_URL = "https://api.together.xyz/v1/images/generations"
STABILITY_API_URL = "https://api.stability.ai/v2beta/stable-image/generate/core"

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/generate', methods=['POST'])
def generate_sketch():
    """Generate sketch from text prompt using Together AI with Stability AI fallback"""
    try:
        data = request.get_json()
        prompt = data.get('prompt', '').strip()
        
        if not prompt:
            return jsonify({
                'success': False,
                'error': 'Please provide a text prompt'
            }), 400
        
        # Enhance prompt for sketch style
        sketch_prompt = f"sketch style, pencil drawing, black and white sketch, line art: {prompt}"
        
        # Try Together AI first
        try:
            logging.info(f"Attempting Together AI generation for prompt: {prompt}")
            image_data = generate_with_together(sketch_prompt)
            if image_data:
                logging.info("Successfully generated image with Together AI")
                return jsonify({
                    'success': True,
                    'image_data': image_data,
                    'provider': 'Together AI'
                })
        except Exception as e:
            logging.warning(f"Together AI failed: {str(e)}")
        
        # Fallback to Stability AI
        try:
            logging.info(f"Attempting Stability AI generation for prompt: {prompt}")
            image_data = generate_with_stability(sketch_prompt)
            if image_data:
                logging.info("Successfully generated image with Stability AI")
                return jsonify({
                    'success': True,
                    'image_data': image_data,
                    'provider': 'Stability AI'
                })
        except Exception as e:
            logging.error(f"Stability AI failed: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'Both AI services failed. Together AI: Service unavailable. Stability AI: {str(e)}'
            }), 500
        
        return jsonify({
            'success': False,
            'error': 'Both AI services are currently unavailable. Please try again later.'
        }), 500
        
    except Exception as e:
        logging.error(f"Unexpected error in generate_sketch: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'An unexpected error occurred. Please try again.'
        }), 500

def generate_with_together(prompt):
    """Generate image using Together AI API"""
    if not TOGETHER_API_KEY:
        raise Exception("Together AI API key not configured")
    
    headers = {
        'Authorization': f'Bearer {TOGETHER_API_KEY}',
        'Content-Type': 'application/json'
    }
    
    payload = {
        'model': 'black-forest-labs/FLUX.1-schnell',
        'prompt': prompt,
        'width': 512,
        'height': 512,
        'steps': 4,
        'n': 1,
        'response_format': 'b64_json'
    }
    
    response = requests.post(
        TOGETHER_API_URL,
        headers=headers,
        json=payload,
        timeout=60
    )
    
    if response.status_code == 200:
        result = response.json()
        if 'data' in result and len(result['data']) > 0:
            return result['data'][0]['b64_json']
    
    raise Exception(f"Together AI API error: {response.status_code} - {response.text}")

def generate_with_stability(prompt):
    """Generate image using Stability AI API"""
    if not STABILITY_API_KEY:
        raise Exception("Stability AI API key not configured")
    
    headers = {
        'Authorization': f'Bearer {STABILITY_API_KEY}',
        'Accept': 'image/*'
    }
    
    # Use form data for Stability AI
    files = {
        'prompt': (None, prompt),
        'output_format': (None, 'png'),
        'aspect_ratio': (None, '1:1'),
        'model': (None, 'sd3-medium'),
        'style_preset': (None, 'line-art')
    }
    
    response = requests.post(
        STABILITY_API_URL,
        headers=headers,
        files=files,
        timeout=60
    )
    
    if response.status_code == 200:
        # Convert binary image to base64
        image_base64 = base64.b64encode(response.content).decode('utf-8')
        return image_base64
    
    raise Exception(f"Stability AI API error: {response.status_code} - {response.text}")

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
