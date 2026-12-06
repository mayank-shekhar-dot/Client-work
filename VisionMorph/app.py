import os
import logging
import base64
import requests
from flask import Flask, request, jsonify, render_template, render_template_string, send_from_directory
from werkzeug.middleware.proxy_fix import ProxyFix

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Stability AI configuration
STABILITY_API_KEY = os.getenv("STABILITY_API_KEY", "sk-Zgk619p3M6ElatGDrDSCkVTyaU8lkbEbqipGtzT1XJVFdlOe")
STABILITY_API_URL = "https://api.stability.ai/v1/generation/stable-diffusion-v1-6/text-to-image"

def generate_image_with_stability(prompt, style_preset=None, width=1024, height=1024, cfg_scale=7, steps=30, samples=1):
    """
    Generate image using Stability AI API
    """
    try:
        headers = {
            "Authorization": f"Bearer {STABILITY_API_KEY}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        
        data = {
            "text_prompts": [{"text": prompt}],
            "cfg_scale": cfg_scale,
            "height": height,
            "width": width,
            "steps": steps,
            "samples": samples
        }
        
        if style_preset:
            data["style_preset"] = style_preset
        
        response = requests.post(STABILITY_API_URL, headers=headers, json=data)
        
        if response.status_code == 200:
            response_data = response.json()
            if "artifacts" in response_data and len(response_data["artifacts"]) > 0:
                # Return base64 encoded image
                return response_data["artifacts"][0]["base64"]
            else:
                logging.error("No artifacts found in response")
                return None
        else:
            logging.error(f"API request failed with status {response.status_code}: {response.text}")
            return None
            
    except Exception as e:
        logging.error(f"Error generating image: {str(e)}")
        return None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate', methods=['POST'])
def generate():
    """
    Handle image generation requests for all tools
    """
    try:
        data = request.json
        tool_type = data.get('tool_type')
        user_input = data.get('input', {})
        
        # Generate prompts based on tool type
        if tool_type == 'text-to-image':
            prompt = user_input.get('prompt', '')
            style = user_input.get('style', 'photographic')
            
        elif tool_type == 'tarot-cards':
            # Generate random tarot-inspired art
            themes = ['mystical', 'ethereal', 'cosmic', 'magical', 'spiritual']
            elements = ['moon', 'stars', 'crystals', 'tarot cards', 'sacred geometry']
            import random
            theme = random.choice(themes)
            element = random.choice(elements)
            prompt = f"beautiful {theme} tarot card art featuring {element}, ornate border, mystical symbols, detailed illustration"
            style = 'fantasy-art'
            
        elif tool_type == 'coloring-book':
            base_prompt = user_input.get('prompt', 'flowers')
            prompt = f"simple black and white line art of {base_prompt}, coloring book style, clean lines, no shading, outlined drawing"
            style = 'line-art'
            
        elif tool_type == 'moodboard':
            theme = user_input.get('theme', 'nature')
            mood = user_input.get('mood', 'peaceful')
            prompt = f"{mood} {theme} concept art, mood board style, atmospheric, inspiring visuals"
            style = 'concept-art'
            
        elif tool_type == 'character-portrait':
            race = user_input.get('race', 'human')
            character_class = user_input.get('class', 'warrior')
            art_style = user_input.get('style', 'realistic')
            prompt = f"{art_style} portrait of a {race} {character_class}, fantasy RPG character art, detailed face, character design"
            style = 'fantasy-art'
            
        elif tool_type == 'story-visualizer':
            story = user_input.get('story', '')
            prompt = f"cinematic scene visualization: {story}, dramatic lighting, detailed environment"
            style = 'cinematic'
            
        elif tool_type == 'product-mockup':
            product = user_input.get('product', 'book')
            description = user_input.get('description', '')
            prompt = f"professional product mockup of {product}, {description}, clean background, commercial photography style"
            style = 'photographic'
            
        elif tool_type == 'world-builder':
            world_type = user_input.get('world_type', 'fantasy')
            element = user_input.get('element', 'castle')
            prompt = f"{world_type} world concept art, {element}, epic landscape, detailed environment design"
            style = 'concept-art'
            
        else:
            return jsonify({'error': 'Unknown tool type'}), 400
        
        # Generate image
        logging.info(f"Generating image for {tool_type} with prompt: {prompt}")
        image_base64 = generate_image_with_stability(prompt, style_preset=style)
        
        if image_base64:
            return jsonify({
                'success': True,
                'image': image_base64,
                'prompt': prompt
            })
        else:
            return jsonify({'error': 'Failed to generate image'}), 500
            
    except Exception as e:
        logging.error(f"Error in generate endpoint: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
