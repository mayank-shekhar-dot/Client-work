import os
import logging
import base64
import requests
from io import BytesIO
from PIL import Image
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import together

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "default_secret_key")
CORS(app)

# Initialize Together AI client
together_client = together.Together(api_key=os.environ.get("TOGETHER_API_KEY", "21c340b3fdc58cf97d62c7c111a4b599c0824e335b5f7a9268460581cb719ba1"))

# Stability AI API configuration
STABILITY_API_KEY = os.environ.get("STABILITY_API_KEY", "sk-dROIRq9tRgduN73CzlKARmPQreb8Mlm58g3ANvo7AxgejeJ5")
STABILITY_API_URL = "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image"

@app.route('/')
def serve_frontend():
    return send_from_directory('templates', 'index.html')

@app.route('/api/generate-image', methods=['POST'])
def generate_image():
    """Generate image using Stability AI via Together AI"""
    try:
        data = request.get_json()
        prompt = data.get('prompt', '')
        style = data.get('style', 'realistic')
        resolution = data.get('resolution', '512x512')
        
        # Style modifications for prompts
        style_modifiers = {
            'realistic': 'photorealistic, high quality, detailed',
            'anime': 'anime style, manga, cel shaded',
            '3d_render': '3D render, CGI, blender, octane render',
            'line_art': 'line art, sketch, black and white drawing'
        }
        
        # Enhance prompt with style
        enhanced_prompt = f"{prompt}, {style_modifiers.get(style, '')}"
        
        # Parse resolution
        width, height = map(int, resolution.split('x'))
        
        # Use Together AI to generate image
        response = together_client.images.generate(
            prompt=enhanced_prompt,
            model="stabilityai/stable-diffusion-xl-base-1.0",
            width=width,
            height=height,
            steps=30,
            n=1
        )
        
        # Extract image data
        image_data = response.data[0]
        image_url = image_data.url if hasattr(image_data, 'url') else None
        
        if image_url:
            # Download and convert to base64
            img_response = requests.get(image_url)
            img_base64 = base64.b64encode(img_response.content).decode('utf-8')
        else:
            # If direct base64 is provided
            img_base64 = image_data.b64_json if hasattr(image_data, 'b64_json') else None
        
        if not img_base64:
            return jsonify({'error': 'Failed to generate image'}), 500
        
        return jsonify({
            'success': True,
            'image': f"data:image/png;base64,{img_base64}",
            'prompt': enhanced_prompt
        })
        
    except Exception as e:
        logging.error(f"Error generating image: {str(e)}")
        return jsonify({'error': f'Failed to generate image: {str(e)}'}), 500

@app.route('/api/analyze-image', methods=['POST'])
def analyze_image():
    """Analyze uploaded image using Together AI LLM"""
    try:
        data = request.get_json()
        image_data = data.get('image', '')
        question = data.get('question', 'Describe this image in detail')
        
        # Remove data:image/...;base64, prefix if present
        if ',' in image_data:
            image_data = image_data.split(',')[1]
        
        # Use Together AI's vision model for image analysis
        response = together_client.chat.completions.create(
            model="meta-llama/Llama-3.2-11B-Vision-Instruct-Turbo",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": question},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_data}"
                            }
                        }
                    ]
                }
            ],
            max_tokens=500
        )
        
        analysis = response.choices[0].message.content
        
        return jsonify({
            'success': True,
            'analysis': analysis
        })
        
    except Exception as e:
        logging.error(f"Error analyzing image: {str(e)}")
        return jsonify({'error': f'Failed to analyze image: {str(e)}'}), 500

@app.route('/api/prompt-suggestions', methods=['POST'])
def get_prompt_suggestions():
    """Generate smart prompt suggestions using Together AI"""
    try:
        data = request.get_json()
        theme = data.get('theme', 'general')
        
        # Use Together AI to generate creative prompts
        response = together_client.chat.completions.create(
            model="meta-llama/Llama-3-8b-chat-hf",
            messages=[
                {
                    "role": "system",
                    "content": "You are a creative AI prompt generator. Generate 4 creative, detailed image generation prompts based on the given theme. Each prompt should be vivid, specific, and inspiring for image generation."
                },
                {
                    "role": "user",
                    "content": f"Generate 4 creative image prompts for the theme: {theme}. Return only the prompts, one per line."
                }
            ],
            max_tokens=300
        )
        
        suggestions = response.choices[0].message.content.strip().split('\n')
        # Clean up suggestions
        suggestions = [s.strip('- ').strip() for s in suggestions if s.strip()]
        
        return jsonify({
            'success': True,
            'suggestions': suggestions[:4]  # Ensure max 4 suggestions
        })
        
    except Exception as e:
        logging.error(f"Error generating prompt suggestions: {str(e)}")
        return jsonify({'error': f'Failed to generate suggestions: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
