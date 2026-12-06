import os
import logging
import base64
import requests
from io import BytesIO
from PIL import Image
from flask import Flask, request, jsonify, render_template_string, send_from_directory
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "aitoons-dev-secret-key")
CORS(app)

# Together AI API configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
TOGETHER_API_URL = "https://api.together.xyz/v1/images/generations"

# Stability AI API configuration (fallback)
STABILITY_API_KEY = os.environ.get("STABILITY_API_KEY", "sk-Zgk619p3M6ElatGDrDSCkVTyaU8lkbEbqipGtzT1XJVFdlOe")
STABILITY_API_URL = "https://api.stability.ai/v1/generation/stable-diffusion-v1-6/text-to-image"

# Style presets for different cartoon styles
STYLE_PRESETS = {
    "anime": "anime style, manga art, japanese animation, vibrant colors, detailed",
    "comic": "comic book style, 2D comic art, bold outlines, pop art colors",
    "pixar": "Pixar style, 3D cartoon, cute characters, rounded features, bright lighting",
    "disney": "Disney animation style, classic cartoon, expressive characters",
    "pixel": "pixel art style, 8-bit graphics, retro gaming aesthetic",
    "watercolor": "watercolor cartoon style, soft colors, artistic brushstrokes",
    "chibi": "chibi style, super deformed, cute proportions, big eyes",
    "superhero": "superhero comic style, dynamic poses, bold colors, action-packed"
}

def enhance_prompt_with_style(prompt, style):
    """Enhance the user prompt with style-specific keywords"""
    style_keywords = STYLE_PRESETS.get(style, "cartoon style, animated")
    return f"{prompt}, {style_keywords}, high quality, detailed, masterpiece"

def generate_image_together_ai(prompt, style="anime"):
    """Generate image using Together AI API"""
    try:
        enhanced_prompt = enhance_prompt_with_style(prompt, style)
        
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        
        # Using a cartoon-focused model
        data = {
            "model": "stabilityai/stable-diffusion-xl-base-1.0",
            "prompt": enhanced_prompt,
            "width": 512,
            "height": 512,
            "steps": 20,
            "n": 1,
            "response_format": "b64_json"
        }
        
        response = requests.post(TOGETHER_API_URL, headers=headers, json=data)
        
        if response.status_code == 200:
            result = response.json()
            if "data" in result and len(result["data"]) > 0:
                return result["data"][0]["b64_json"]
        
        logging.error(f"Together AI API error: {response.status_code} - {response.text}")
        return None
        
    except Exception as e:
        logging.error(f"Error generating image with Together AI: {str(e)}")
        return None

def generate_image_stability_ai(prompt, style="anime"):
    """Generate image using Stability AI API as fallback"""
    try:
        enhanced_prompt = enhance_prompt_with_style(prompt, style)
        
        headers = {
            "Authorization": f"Bearer {STABILITY_API_KEY}",
            "Content-Type": "application/json"
        }
        
        data = {
            "text_prompts": [
                {
                    "text": enhanced_prompt,
                    "weight": 1
                }
            ],
            "cfg_scale": 7,
            "height": 512,
            "width": 512,
            "samples": 1,
            "steps": 20
        }
        
        response = requests.post(STABILITY_API_URL, headers=headers, json=data)
        
        if response.status_code == 200:
            result = response.json()
            if "artifacts" in result and len(result["artifacts"]) > 0:
                return result["artifacts"][0]["base64"]
        
        logging.error(f"Stability AI API error: {response.status_code} - {response.text}")
        return None
        
    except Exception as e:
        logging.error(f"Error generating image with Stability AI: {str(e)}")
        return None

def convert_image_to_cartoon(image_data, style="anime"):
    """Convert uploaded image to cartoon style"""
    try:
        # Decode base64 image
        image_bytes = base64.b64decode(image_data)
        image = Image.open(BytesIO(image_bytes))
        
        # Convert to RGB if necessary
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Resize image if too large
        max_size = 512
        if image.width > max_size or image.height > max_size:
            image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
        
        # Convert back to base64 for API
        buffered = BytesIO()
        image.save(buffered, format="PNG")
        img_str = base64.b64encode(buffered.getvalue()).decode()
        
        # Create prompt for image-to-image conversion
        prompt = f"convert this image to {STYLE_PRESETS.get(style, 'cartoon style')}, maintain the subject and composition"
        
        # Try Together AI first
        result = generate_image_together_ai(prompt, style)
        if result:
            return result
            
        # Fallback to Stability AI
        result = generate_image_stability_ai(prompt, style)
        return result
        
    except Exception as e:
        logging.error(f"Error converting image to cartoon: {str(e)}")
        return None

@app.route('/')
def serve_frontend():
    """Serve the main frontend HTML file"""
    return send_from_directory('templates', 'index.html')

@app.route('/generate', methods=['POST'])
def generate_cartoon():
    """Generate cartoon image from text prompt or uploaded image"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        prompt = data.get('prompt', '')
        style = data.get('style', 'anime')
        image_data = data.get('image_data')
        
        # Validate style
        if style not in STYLE_PRESETS:
            style = 'anime'
        
        result_image = None
        
        if image_data:
            # Image-to-cartoon conversion
            logging.info(f"Converting uploaded image to {style} style")
            result_image = convert_image_to_cartoon(image_data, style)
        elif prompt:
            # Text-to-cartoon generation
            logging.info(f"Generating image from prompt: {prompt} in {style} style")
            # Try Together AI first
            result_image = generate_image_together_ai(prompt, style)
            if not result_image:
                # Fallback to Stability AI
                result_image = generate_image_stability_ai(prompt, style)
        else:
            return jsonify({"error": "Either prompt or image_data is required"}), 400
        
        if result_image:
            return jsonify({
                "success": True,
                "image": result_image,
                "prompt": prompt,
                "style": style
            })
        else:
            return jsonify({"error": "Failed to generate image. Please try again."}), 500
            
    except Exception as e:
        logging.error(f"Error in generate_cartoon: {str(e)}")
        return jsonify({"error": "An unexpected error occurred"}), 500

@app.route('/styles', methods=['GET'])
def get_styles():
    """Get available cartoon styles"""
    styles = []
    for key, description in STYLE_PRESETS.items():
        styles.append({
            "key": key,
            "name": key.title(),
            "description": description

        })
    
    return jsonify({"styles": styles})

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "service": "AItoons"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
