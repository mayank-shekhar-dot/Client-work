import os
import base64
import logging
import random
import io
import requests
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, send_from_directory
from PIL import Image
import json
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")

# API Configuration
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1")
STABILITY_API_KEY = os.environ.get("STABILITY_API_KEY", "sk-Zgk619p3M6ElatGDrDSCkVTyaU8lkbEbqipGtzT1XJVFdlOe")

# Creative style templates
STYLE_TEMPLATES = {
    "fantasy": "magical fantasy art, mystical, enchanted, ethereal",
    "cyberpunk": "cyberpunk style, neon lights, futuristic, high-tech, dystopian",
    "3d_render": "3D render, high quality, photorealistic, octane render",
    "anime": "anime style, manga art, Japanese animation",
    "oil_painting": "oil painting, classical art, fine art, detailed brushwork",
    "watercolor": "watercolor painting, soft colors, artistic, flowing",
    "sketch": "pencil sketch, hand-drawn, artistic lines, monochrome",
    "cartoon": "cartoon style, colorful, fun, animated",
    "photorealistic": "photorealistic, ultra-detailed, sharp focus, professional photography",
    "vintage": "vintage style, retro, aged, classic aesthetic"
}

# Category templates
CATEGORY_TEMPLATES = {
    "portrait": "professional portrait, detailed face, studio lighting, high quality",
    "landscape": "beautiful landscape, scenic view, natural lighting, wide angle",
    "abstract": "abstract art, modern, geometric patterns, creative composition",
    "architecture": "architectural photography, building design, structural details",
    "nature": "nature photography, wildlife, natural environment, outdoor scene",
    "technology": "technology concept, modern devices, futuristic design",
    "food": "food photography, delicious meal, appetizing presentation",
    "fashion": "fashion photography, stylish clothing, model pose, trendy",
    "ui_design": "UI design mockup, clean interface, modern web design, user experience"
}

# Random creative prompts
RANDOM_PROMPTS = [
    "A mystical forest with glowing mushrooms and fairy lights",
    "A futuristic cityscape with flying cars and neon billboards",
    "A cozy mountain cabin during a snowy winter evening",
    "An underwater palace with mermaids and colorful coral",
    "A steampunk airship floating among the clouds",
    "A magical library with floating books and ancient scrolls",
    "A cyberpunk samurai in a rain-soaked Tokyo street",
    "A crystal cave with rainbow reflections and precious gems",
    "A space station orbiting a distant planet with multiple moons",
    "A Victorian greenhouse filled with exotic plants and butterflies"
]

def initialize_session():
    """Initialize session variables"""
    if 'generation_history' not in session:
        session['generation_history'] = []
    if 'current_theme' not in session:
        session['current_theme'] = 'light'

def generate_image_together(prompt):
    """Generate image using Together AI API"""
    try:
        url = "https://api.together.xyz/v1/images/generations"
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        data = {
            "model": "stabilityai/stable-diffusion-xl-base-1.0",
            "prompt": prompt,
            "width": 1024,
            "height": 1024,
            "steps": 30,
            "n": 1
        }
        
        response = requests.post(url, headers=headers, json=data, timeout=60)
        response.raise_for_status()
        
        result = response.json()
        if 'data' in result and len(result['data']) > 0:
            return result['data'][0]['url']
        else:
            raise Exception("No image data returned from Together AI")
            
    except Exception as e:
        logging.error(f"Together AI API error: {str(e)}")
        raise

def generate_image_stability(prompt):
    """Generate image using Stability AI API"""
    try:
        url = "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image"
        headers = {
            "Authorization": f"Bearer {STABILITY_API_KEY}",
            "Content-Type": "application/json"
        }
        data = {
            "text_prompts": [{"text": prompt}],
            "cfg_scale": 7,
            "height": 1024,
            "width": 1024,
            "steps": 30,
            "samples": 1
        }
        
        response = requests.post(url, headers=headers, json=data, timeout=60)
        response.raise_for_status()
        
        result = response.json()
        if 'artifacts' in result and len(result['artifacts']) > 0:
            image_data = result['artifacts'][0]['base64']
            return f"data:image/png;base64,{image_data}"
        else:
            raise Exception("No image data returned from Stability AI")
            
    except Exception as e:
        logging.error(f"Stability AI API error: {str(e)}")
        raise

def generate_image_with_fallback(prompt):
    """Generate image with automatic fallback between APIs"""
    errors = []
    
    # Try Together AI first
    try:
        if TOGETHER_API_KEY:
            image_url = generate_image_together(prompt)
            return image_url, "together"
    except Exception as e:
        errors.append(f"Together AI: {str(e)}")
        logging.warning(f"Together AI failed: {str(e)}")
    
    # Fallback to Stability AI
    try:
        if STABILITY_API_KEY:
            image_data = generate_image_stability(prompt)
            return image_data, "stability"
    except Exception as e:
        errors.append(f"Stability AI: {str(e)}")
        logging.warning(f"Stability AI failed: {str(e)}")
    
    # Both APIs failed
    raise Exception(f"Both APIs failed: {'; '.join(errors)}")

def describe_image(image_data):
    """Generate descriptive prompt from image using Together AI"""
    try:
        # Convert image to base64 if it's not already
        if isinstance(image_data, bytes):
            image_b64 = base64.b64encode(image_data).decode()
        else:
            image_b64 = image_data
        
        url = "https://api.together.xyz/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        data = {
            "model": "meta-llama/Llama-Vision-Free",
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "Describe this image in detail as a prompt for AI image generation. Focus on visual elements, style, colors, composition, and mood. Be descriptive and specific."
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_b64}"
                            }
                        }
                    ]
                }
            ],
            "max_tokens": 300
        }
        
        response = requests.post(url, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        
        result = response.json()
        if 'choices' in result and len(result['choices']) > 0:
            return result['choices'][0]['message']['content']
        else:
            raise Exception("No description returned")
            
    except Exception as e:
        logging.error(f"Image description error: {str(e)}")
        return "Unable to generate description from image"

def enhance_prompt(prompt, style=None):
    """Enhance prompt with AI suggestions"""
    try:
        style_addition = ""
        if style and style in STYLE_TEMPLATES:
            style_addition = f", {STYLE_TEMPLATES[style]}"
        
        url = "https://api.together.xyz/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {TOGETHER_API_KEY}",
            "Content-Type": "application/json"
        }
        data = {
            "model": "meta-llama/Llama-3.2-3B-Instruct-Turbo",
            "messages": [
                {
                    "role": "user",
                    "content": f"Enhance this image generation prompt to be more detailed and artistic: '{prompt}'{style_addition}. Add specific details about lighting, composition, and visual style. Keep it under 200 words."
                }
            ],
            "max_tokens": 200
        }
        
        response = requests.post(url, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        
        result = response.json()
        if 'choices' in result and len(result['choices']) > 0:
            return result['choices'][0]['message']['content']
        else:
            return prompt + style_addition
            
    except Exception as e:
        logging.error(f"Prompt enhancement error: {str(e)}")
        return prompt + (f", {STYLE_TEMPLATES[style]}" if style and style in STYLE_TEMPLATES else "")

@app.route('/')
def index():
    return send_from_directory('templates', 'index.html')

@app.route('/generate', methods=['POST'])
def generate():
    try:
        prompt = request.form.get('prompt', '').strip()
        style = request.form.get('style', '')
        enhance = request.form.get('enhance') == 'true'
        
        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400
        
        # Enhance prompt if requested
        if enhance:
            prompt = enhance_prompt(prompt, style)
        elif style and style in STYLE_TEMPLATES:
            prompt = f"{prompt}, {STYLE_TEMPLATES[style]}"
        
        # Generate image with fallback
        image_url, api_used = generate_image_with_fallback(prompt)
        
        # Add to history
        history_entry = {
            'prompt': prompt,
            'image_url': image_url,
            'api_used': api_used,
            'timestamp': datetime.now().isoformat(),
            'style': style
        }
        
        if 'generation_history' not in session:
            session['generation_history'] = []
        session['generation_history'].insert(0, history_entry)
        
        # Keep only last 10 entries
        session['generation_history'] = session['generation_history'][:10]
        session.modified = True
        
        return jsonify({
            'success': True,
            'image_url': image_url,
            'prompt': prompt,
            'api_used': api_used
        })
        
    except Exception as e:
        logging.error(f"Generation error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/describe', methods=['POST'])
def describe():
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image file provided'}), 400
        
        file = request.files['image']
        if file.filename == '':
            return jsonify({'error': 'No image file selected'}), 400
        
        # Read and process image
        image_data = file.read()
        
        # Generate description
        description = describe_image(image_data)
        
        return jsonify({
            'success': True,
            'description': description
        })
        
    except Exception as e:
        logging.error(f"Description error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/random_prompt')
def random_prompt():
    prompt = random.choice(RANDOM_PROMPTS)
    return jsonify({'prompt': prompt})

@app.route('/template/<category>')
def get_template(category):
    if category in CATEGORY_TEMPLATES:
        return jsonify({'template': CATEGORY_TEMPLATES[category]})
    else:
        return jsonify({'error': 'Template not found'}), 404

@app.route('/history')
def history():
    initialize_session()
    return jsonify({'history': session.get('generation_history', [])})

@app.route('/toggle_theme', methods=['POST'])
def toggle_theme():
    current_theme = session.get('current_theme', 'light')
    new_theme = 'dark' if current_theme == 'light' else 'light'
    session['current_theme'] = new_theme
    return jsonify({'theme': new_theme})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
